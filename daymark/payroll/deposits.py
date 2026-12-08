"""Independently approved employee deposit returns against native liability balances."""

import frappe
from frappe.utils import getdate

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.employees.policies import profile
from daymark.integrations.erpnext.finance import ensure_open_period
from daymark.integrations.hrms import payroll as hrms
from daymark.payroll.configuration import settings_for
from daymark.payroll.preview import balance
from daymark.payroll.services import lock


def eligible(campus, employee, amount, posting_date, settings):
    person = profile(campus, employee)
    exit_date = frappe.db.get_value("Employee", employee, "relieving_date")
    require(
        exit_date and getdate(exit_date) <= getdate(posting_date),
        "Record the employee's approved exit before returning a deposit.",
        "CONFLICT",
        409,
    )
    ensure_open_period(settings.company, posting_date)
    require(
        not frappe.db.exists(
            "GL Entry",
            {
                "company": settings.company,
                "account": settings.deposit_account,
                "party_type": "Employee",
                "party": employee,
                "is_cancelled": 0,
                "posting_date": [">", posting_date],
            },
        ),
        "Later deposit movements exist. Use a current settlement date.",
        "CONFLICT",
        409,
    )
    require(
        money(amount) <= balance(settings, employee, settings.deposit_account, credit=True),
        "The requested return exceeds this employee's refundable deposit liability.",
        "CONFLICT",
        409,
    )
    for run in frappe.get_all(
        "Daymark Payroll Run",
        filters={"campus": campus, "state": ["in", ["Prepared", "Posted"]]},
        fields=["preview"],
    ):
        require(
            not any(r["employee"] == employee for r in frappe.parse_json(run.preview)["rows"]),
            "Complete or reject the employee's pending/unpaid payroll before settling their deposit.",
            "CONFLICT",
            409,
        )
    return person


def request(data):
    access = authorize(data.campus, "payroll")

    def action():
        lock(access.campus)
        settings = settings_for(access.campus)
        eligible(access.campus, data.employee, data.amount, data.posting_date, settings)
        require(
            not frappe.db.exists(
                "Daymark Deposit Return",
                {"campus": access.campus, "employee": data.employee, "state": "Pending"},
            ),
            "Review the existing deposit return first.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Deposit Return",
            data.model_dump(mode="json", exclude={"idempotency_key"})
            | {"state": "Pending", "revision": 1, "requested_by": access.user},
        )
        audit(
            access,
            "payroll.deposit_return_requested",
            doc.doctype,
            doc.name,
            {"amount": str(data.amount)},
        )
        from daymark.notifications.events import role_event

        role_event(
            access,
            "payroll.approval",
            "deposit-return:" + doc.name,
            {"Owner", "Principal"},
            "Employee deposit return needs review",
            "/payroll",
            [access.user],
        )
        return {"record": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "payroll.deposit_return", data.idempotency_key, data.model_dump(mode="json"), action
    )


def review(data):
    access = authorize(data.campus, "payroll")
    require_roles(access, "Owner", "Principal")

    def action():
        lock(access.campus)
        require(
            frappe.db.exists(
                "Daymark Deposit Return", {"name": data.record, "campus": access.campus}
            ),
            "Deposit return unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Deposit Return", data.record)
        employee = profile(access.campus, doc.employee)
        require(
            access.user not in {employee.user, doc.requested_by},
            "Another owner or principal must review this deposit return.",
            "FORBIDDEN",
            403,
        )
        require(
            doc.revision == data.expected_revision,
            "This request changed. Reload before review.",
            "CONFLICT",
            409,
        )
        settings = settings_for(access.campus)
        if data.action == "Reverse":
            require(
                doc.state == "Paid",
                "Only a posted deposit return can be reversed.",
                "CONFLICT",
                409,
            )
            hrms.cancel(settings, "Journal Entry", doc.journal_entry)
            doc.state = "Reversed"
        else:
            require(
                doc.state == "Pending",
                "This deposit return has already been reviewed.",
                "CONFLICT",
                409,
            )
            if data.action == "Reject":
                doc.state = "Rejected"
            else:
                eligible(access.campus, doc.employee, doc.amount, doc.posting_date, settings)
                doc.journal_entry = hrms.journal(
                    settings,
                    doc.posting_date,
                    [
                        hrms.line(
                            settings, settings.deposit_account, doc.amount, doc.employee, debit=True
                        ),
                        hrms.line(settings, settings.cash_account, doc.amount),
                    ],
                    "Daymark employee deposit return " + doc.name,
                ).name
                doc.state = "Paid"
            doc.approved_by = access.user
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "payroll.deposit_return_" + data.action.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "amount": str(money(doc.amount)), "journal": doc.journal_entry},
        )
        return {"record": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access,
        "payroll.deposit_return_review",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )
