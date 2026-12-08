from datetime import date, timedelta

import frappe
from frappe.utils import getdate

from daymark.core.errors import require


def profile(campus, employee, *, lock=False):
    name = frappe.db.get_value(
        "Daymark Employee Profile", {"employee": employee, "campus": campus}, "name"
    )
    require(name, "This employee is unavailable.", "NOT_FOUND", 404)
    if lock:
        frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Employee Profile` WHERE name=%s FOR UPDATE", name
        )
        frappe.db.sql("SELECT name FROM `tabEmployee` WHERE name=%s FOR UPDATE", employee)
    return frappe.get_doc("Daymark Employee Profile", name)


def policy_on(campus, day):
    names = frappe.get_all(
        "Daymark Staff Policy",
        filters={"campus": campus, "effective_from": ["<=", day]},
        pluck="name",
        order_by="effective_from desc",
        limit=1,
    )
    require(names, "Approve a staff policy effective on this date first.", "NOT_CONFIGURED", 409)
    return frappe.get_doc("Daymark Staff Policy", names[0])


def working_dates(policy, start, end):
    start, end = getdate(start), getdate(end)
    calendar = frappe.get_doc("Holiday List", policy.holiday_list)
    require(
        getdate(calendar.from_date) <= start <= end <= getdate(calendar.to_date),
        "The staff calendar does not cover this period. Configure the required academic calendar first.",
        "NOT_CONFIGURED",
        409,
    )
    holidays = {getdate(row.holiday_date) for row in calendar.holidays}
    return [
        start + timedelta(days=n)
        for n in range((end - start).days + 1)
        if start + timedelta(days=n) not in holidays
    ]


def leave_year(policy, day):
    day = getdate(day)
    year = day.year if day.month >= policy.leave_year_start_month else day.year - 1
    start = date(year, policy.leave_year_start_month, 1)
    return start, date(year + 1, policy.leave_year_start_month, 1) - timedelta(days=1)


def require_open_period(campus, start, end=None):
    frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", campus)
    start, end = getdate(start), getdate(end or start)
    periods = frappe.get_all(
        "Daymark Staff Period",
        filters={"campus": campus, "period": ["between", [str(start)[:7], str(end)[:7]]]},
        fields=["period", "state"],
    )
    require(
        all(p.state == "Open" for p in periods),
        "Staff records in this period are finalized. Request an approved reopening or payroll adjustment.",
        "CONFLICT",
        409,
    )


def approved_contract(employee, day):
    names = frappe.get_all(
        "Daymark Contract",
        filters={"employee": employee, "state": "Approved", "effective_from": ["<=", day]},
        pluck="name",
        order_by="effective_from desc",
        limit=1,
    )
    if not names:
        return None
    doc = frappe.get_doc("Daymark Contract", names[0])
    return doc if not doc.effective_to or getdate(doc.effective_to) >= getdate(day) else None
