import frappe
from frappe.utils import getdate

from daymark.academics.calendar import calendar_for
from daymark.core.errors import require


def assign_calendar(campus, employee, day):
    calendar = calendar_for(campus, day)
    prior = frappe.get_all(
        "Holiday List Assignment",
        filters={
            "assigned_to": employee,
            "applicable_for": "Employee",
            "docstatus": 1,
            "from_date": ["<=", day],
        },
        fields=["holiday_list", "from_date"],
        order_by="from_date desc",
        limit=1,
    )
    if prior and prior[0].holiday_list == calendar:
        return
    require(
        not prior or getdate(prior[0].from_date) != getdate(day),
        "A different employee calendar already begins on this date.",
        "CONFLICT",
        409,
    )
    doc = frappe.get_doc(
        {
            "doctype": "Holiday List Assignment",
            "assigned_to": employee,
            "applicable_for": "Employee",
            "from_date": day,
            "holiday_list": calendar,
            "custom_daymark_campus": campus,
        }
    ).insert(ignore_permissions=True)
    doc.flags.ignore_permissions = True
    doc.submit()
