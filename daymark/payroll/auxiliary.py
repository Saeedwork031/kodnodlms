import frappe

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.employees.policies import profile
from daymark.integrations.hrms import payroll as hrms
from daymark.payroll.configuration import settings_for
from daymark.payroll.preview import posted_rows
from daymark.payroll.services import lock, scoped_run
from daymark.staff_attendance.policies import month_bounds, period_record


def open_target(campus, period):
    month_bounds(period)
    record = period_record(campus, period)
    require(
        not record or record.state != "Payroll Closed",
        "This payroll month is closed. Choose a later open month.",
        "CONFLICT",
        409,
    )


def request(data, kind):
    access = authorize(data.campus, "payroll")

    def action():
        lock(access.campus)
        profile(access.campus, data.employee)
        settings_for(access.campus)
        if kind == "Advance":
            require(data.installment <= data.amount, "An installment cannot exceed the advance.")
            require(
                str(data.posting_date)[:7] <= data.first_period,
                "Recovery cannot precede advance payment.",
            )
            open_target(access.campus, data.first_period)
        else:
            source = scoped_run(access.campus, data.source_run)
            require(
                source.state in {"Posted", "Paid"}, "Adjustments require a posted source payroll."
            )
            require(
                any(
                    r["employee"] == data.employee
                    for r in frappe.parse_json(source.preview)["rows"]
                ),
                "The employee is not in the source payroll.",
            )
            require(
                data.target_period > source.period, "Use a later month for payroll adjustments."
            )
            open_target(access.campus, data.target_period)
        doc = insert_owned(
            "Daymark Salary Advance" if kind == "Advance" else "Daymark Payroll Adjustment",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Pending", "revision": 1, "requested_by": access.user},
        )
        audit(access, "payroll." + kind.lower() + "_requested", doc.doctype, doc.name)
        return {"record": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access,
        "payroll.request_" + kind.lower(),
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )


def review(data):
    if data.kind == "Deposit Return":
        from daymark.payroll.deposits import review as review_deposit

        return review_deposit(data)
    access = authorize(data.campus, "payroll")
    require_roles(access, "Owner", "Principal")

    def action():
        lock(access.campus)
        doctype = (
            "Daymark Salary Advance" if data.kind == "Advance" else "Daymark Payroll Adjustment"
        )
        require(
            frappe.db.exists(doctype, {"name": data.record, "campus": access.campus}),
            "Payroll request unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc(doctype, data.record)
        employee = profile(access.campus, doc.employee)
        require(
            access.user not in {employee.user, doc.requested_by},
            "This request needs an independent owner or principal.",
            "FORBIDDEN",
            403,
        )
        require(
            doc.revision == data.expected_revision,
            "The request changed. Reload before review.",
            "CONFLICT",
            409,
        )
        settings = settings_for(access.campus)
        if data.action == "Reverse":
            require(
                data.kind == "Advance" and doc.state == "Paid",
                "Only a paid, unrecovered advance can be reversed.",
            )
            require(
                not any(
                    any(a["advance"] == doc.name for a in row["advances"])
                    for row in posted_rows(access.campus, doc.employee)
                ),
                "Reverse dependent payroll first or use an approved accounting adjustment.",
                "CONFLICT",
                409,
            )
            hrms.cancel(settings, "Journal Entry", doc.journal_entry)
            doc.state = "Reversed"
        else:
            require(
                doc.state == "Pending", "This request has already been reviewed.", "CONFLICT", 409
            )
            if data.action == "Reject":
                doc.state = "Rejected"
            elif data.kind == "Advance":
                open_target(access.campus, doc.first_period)
                doc.journal_entry = hrms.journal(
                    settings,
                    doc.posting_date,
                    [
                        hrms.line(
                            settings, settings.advance_account, doc.amount, doc.employee, debit=True
                        ),
                        hrms.line(settings, settings.cash_account, doc.amount),
                    ],
                    "Daymark salary advance " + doc.name,
                ).name
                doc.state = "Paid"
            else:
                open_target(access.campus, doc.target_period)
                require(
                    scoped_run(access.campus, doc.source_run).state in {"Posted", "Paid"},
                    "The original payroll has been reversed.",
                    "CONFLICT",
                    409,
                )
                doc.state = "Approved"
            doc.approved_by = access.user
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "payroll." + data.kind.lower() + "_" + data.action.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "amount": str(money(doc.amount)), "state": doc.state},
        )
        return {"record": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access,
        "payroll.auxiliary_review",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )
