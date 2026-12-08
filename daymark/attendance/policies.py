import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require


def versions(campus):
    return frappe.get_all(
        "Daymark Attendance Policy",
        filters={"campus": campus},
        fields=[
            "name",
            "version",
            "effective_from",
            "late_credit",
            "excused_denominator",
            "reason",
        ],
        order_by="effective_from desc",
    )


def policy_on(rows, day):
    return next((row for row in rows if getdate(row.effective_from) <= getdate(day)), None)


def workspace(campus):
    access = authorize(campus, "attendance")
    return {
        "policies": versions(campus),
        "can_approve": bool(access.roles & {"Owner", "Principal"}),
        "definition": "Physical presence includes Late. The approved policy controls percentage credit and whether excused absences enter its denominator. Unmarked eligible days always remain in the denominator.",
    }


def configure(data):
    access = authorize(data.campus, "attendance")
    require_roles(access, "Owner", "Principal")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        prior = versions(access.campus)
        from daymark.academics.calendar import calendar_for

        calendar_for(access.campus, data.effective_from)
        if prior:
            require(
                data.effective_from > max(getdate(today()), getdate(prior[0].effective_from)),
                "Policy changes must start after today and the previous version; historical percentages retain their policy.",
                "CONFLICT",
                409,
            )
        doc = insert_owned(
            "Daymark Attendance Policy",
            {
                **data.model_dump(exclude={"idempotency_key"}, mode="json"),
                "version": max([r.version for r in prior] or [0]) + 1,
                "approved_by": access.user,
            },
        )
        audit(access, "attendance.policy_approved", doc.doctype, doc.name)
        return {"policy": doc.name, "version": doc.version}

    return execute(
        access, "attendance.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )
