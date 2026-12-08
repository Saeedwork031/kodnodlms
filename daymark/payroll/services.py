import frappe
from frappe.utils import getdate

from daymark.core.commands import audit, execute, fingerprint
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.employees.policies import profile
from daymark.integrations.hrms import payroll as hrms
from daymark.payroll.configuration import settings_for
from daymark.payroll.preview import build
from daymark.staff_attendance.policies import month_bounds, period_record


def lock(campus):
    frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)


def scoped_run(campus, name):
    require(
        frappe.db.exists("Daymark Payroll Run", {"name": name, "campus": campus}),
        "Payroll run unavailable.",
        "NOT_FOUND",
        404,
    )
    return frappe.get_doc("Daymark Payroll Run", name)


def prepare(data):
    access = authorize(data.campus, "payroll")

    def action():
        lock(access.campus)
        require(
            not frappe.db.exists(
                "Daymark Payroll Run",
                {
                    "campus": access.campus,
                    "period": data.period,
                    "state": ["in", ["Prepared", "Posted", "Paid"]],
                },
            ),
            "A payroll run already exists for this month.",
            "CONFLICT",
            409,
        )
        preview = build(
            access.campus, data.period, [r.model_dump(mode="json") for r in data.withholding]
        )
        versions = frappe.get_all(
            "Daymark Payroll Run",
            filters={"campus": access.campus, "period": data.period},
            pluck="version",
        )
        run = insert_owned(
            "Daymark Payroll Run",
            {
                "campus": access.campus,
                "company": settings_for(access.campus).company,
                "period": data.period,
                "version": max(versions, default=0) + 1,
                "state": "Prepared",
                "revision": 1,
                "preview": frappe.as_json(preview),
                "fingerprint": fingerprint(preview),
                "prepared_by": access.user,
                "reason": data.reason,
                "native_documents": "[]",
            },
        )
        audit(
            access,
            "payroll.prepared",
            run.doctype,
            run.name,
            {"period": data.period, "fingerprint": run.fingerprint},
        )
        from daymark.notifications.events import role_event

        role_event(
            access,
            "payroll.approval",
            f"payroll-review:{run.name}",
            {"Owner", "Principal"},
            "Payroll approval requested",
            "/payroll/" + run.name,
            [access.user],
        )
        return result(run)

    return execute(
        access, "payroll.prepare", data.idempotency_key, data.model_dump(mode="json"), action
    )


def result(run):
    return {
        "run": run.name,
        "state": run.state,
        "revision": run.revision,
        "accrual_entry": run.accrual_entry,
        "payment_entry": run.payment_entry,
    }


def independent(access, run, preview):
    require_roles(access, "Owner", "Principal")
    require(
        access.user != run.prepared_by,
        "Another owner or principal must approve this payroll.",
        "FORBIDDEN",
        403,
    )
    require(
        not any(profile(access.campus, r["employee"]).user == access.user for r in preview["rows"]),
        "An approver cannot approve their own salary. Assign another owner or principal.",
        "FORBIDDEN",
        403,
    )


def review(data):
    access = authorize(data.campus, "payroll")

    def action():
        lock(access.campus)
        run = scoped_run(access.campus, data.run)
        require(
            run.revision == data.expected_revision,
            "Payroll changed. Reload before continuing.",
            "CONFLICT",
            409,
        )
        settings, preview = settings_for(access.campus), frappe.parse_json(run.preview)
        if data.action in {"Approve", "Reject"}:
            independent(access, run, preview)
            require(
                run.state == "Prepared", "Only a prepared run can be reviewed.", "CONFLICT", 409
            )
            if data.action == "Reject":
                run.state = "Rejected"
            else:
                current = build(access.campus, run.period, preview["withholding"])
                require(
                    fingerprint(current) == run.fingerprint,
                    "Payroll inputs changed. Reject this preview and prepare it again.",
                    "CONFLICT",
                    409,
                )
                native = [hrms.salary_slip(settings, run, r) for r in preview["rows"]]
                run.accrual_entry = hrms.accrue(settings, run, preview)
                for row in native:
                    # Native Salary Slip exposes this link specifically for its accrual journal.
                    frappe.get_doc("Salary Slip", row["salary_slip"]).db_set(
                        "journal_entry", run.accrual_entry
                    )
                run.native_documents = frappe.as_json(native)
                run.state, run.approved_by = "Posted", access.user
                staff = period_record(access.campus, run.period)
                staff.state, staff.revision = "Payroll Closed", staff.revision + 1
                save_owned(staff)
        elif data.action == "Pay":
            require_roles(access, "Owner", "Principal", "Accountant")
            require(
                run.state == "Posted" and run.approved_by,
                "Independent payroll approval is required before payment.",
                "CONFLICT",
                409,
            )
            for source in frappe.parse_json(run.native_documents):
                slip = frappe.get_doc("Salary Slip", source["salary_slip"])
                expected = next(r for r in preview["rows"] if r["employee"] == source["employee"])

                require(
                    slip.docstatus == 1 and money(slip.net_pay) == money(expected["net"]),
                    "A salary slip changed after approval. Reconcile the run before payment.",
                    "CONFLICT",
                    409,
                )
            require(
                not run.accrual_entry
                or frappe.db.get_value("Journal Entry", run.accrual_entry, "docstatus") == 1,
                "The accrual journal is no longer posted. Reconcile it before payment.",
                "CONFLICT",
                409,
            )
            require(
                data.posting_date and getdate(data.posting_date) >= month_bounds(run.period)[1],
                "Choose a payment date on or after the payroll month end.",
            )
            require(len(data.payment_reference) >= 3, "Enter a payment reference.")
            require(
                not frappe.db.exists(
                    "Daymark Payroll Run",
                    {
                        "company": run.company,
                        "state": "Paid",
                        "payment_reference": data.payment_reference,
                    },
                ),
                "This payment reference was already used for payroll.",
                "CONFLICT",
                409,
            )
            run.payment_entry = hrms.pay(
                settings, run, preview, data.posting_date, data.payment_reference
            )
            run.state, run.paid_by, run.payment_reference = (
                "Paid",
                access.user,
                data.payment_reference,
            )
        else:
            independent(access, run, preview)
            require(
                run.state in {"Posted", "Paid"},
                "Only posted payroll can be reversed.",
                "CONFLICT",
                409,
            )
            require(
                not frappe.db.exists(
                    "Daymark Payroll Run",
                    {
                        "campus": access.campus,
                        "period": [">", run.period],
                        "state": ["in", ["Posted", "Paid"]],
                    },
                ),
                "Later payroll depends on this run. Use a reviewed adjustment or reverse later runs first.",
                "CONFLICT",
                409,
            )
            require(
                not frappe.db.exists(
                    "Daymark Payroll Adjustment",
                    {"source_run": run.name, "state": ["in", ["Pending", "Approved"]]},
                ),
                "An adjustment refers to this payroll. Resolve its approval before reversal.",
                "CONFLICT",
                409,
            )
            from daymark.payroll.preview import balance

            for row in preview["rows"]:
                require(
                    balance(settings, row["employee"], settings.deposit_account, credit=True)
                    >= money(row["amounts"]["deposit"]),
                    "A returned deposit depends on this payroll. Reverse the deposit return before reversing its source payroll.",
                    "CONFLICT",
                    409,
                )
            hrms.cancel(settings, "Journal Entry", run.payment_entry)
            for row in frappe.parse_json(run.native_documents):
                hrms.cancel(settings, "Salary Slip", row["salary_slip"], row["employee"])
            hrms.cancel(settings, "Journal Entry", run.accrual_entry)
            for row in frappe.parse_json(run.native_documents):
                for name in row["additional_salary"]:
                    hrms.cancel(settings, "Additional Salary", name, row["employee"])
                hrms.cancel(
                    settings, "Salary Structure Assignment", row["assignment"], row["employee"]
                )
            run.state = "Reversed"
            staff = period_record(access.campus, run.period)
            staff.state, staff.revision = "Finalized", staff.revision + 1
            save_owned(staff)
        run.reason, run.revision = data.reason, run.revision + 1
        save_owned(run)
        audit(
            access,
            "payroll." + data.action.lower(),
            run.doctype,
            run.name,
            {
                "reason": data.reason,
                "state": run.state,
                "accrual": run.accrual_entry,
                "payment": run.payment_entry,
            },
        )
        return result(run)

    return execute(
        access, "payroll.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
