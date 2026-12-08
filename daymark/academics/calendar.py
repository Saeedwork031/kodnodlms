"""Date-based campus calendars. A new session never replaces historical calendars."""

from datetime import timedelta

import frappe
from frappe.utils import getdate

from daymark.core.commands import stable_id
from daymark.core.documents import insert_owned
from daymark.core.errors import require


def retain_current(campus):
    """Idempotent additive migration for the original single-session campus model."""
    doc = frappe.get_doc("Daymark Campus", campus)
    name = stable_id(campus, doc.academic_year, "academic-session")
    if frappe.db.exists("Daymark Academic Session", name):
        return name
    year = frappe.get_doc("Academic Year", doc.academic_year)
    require(doc.holiday_list, "Configure this campus calendar first.", "NOT_CONFIGURED", 409)
    insert_owned(
        "Daymark Academic Session",
        {
            "campus": campus,
            "academic_year": doc.academic_year,
            "starts_on": year.year_start_date,
            "ends_on": year.year_end_date,
            "holiday_list": doc.holiday_list,
            "working_days": doc.working_days,
            "approved_by": doc.owner if frappe.db.exists("User", doc.owner) else "Administrator",
            "reason": "Retained original campus setup and calendar; no dates or records changed.",
        },
        name=name,
    )
    return name


def sessions(campus):
    return frappe.get_all(
        "Daymark Academic Session",
        filters={"campus": campus},
        fields=["name", "academic_year", "starts_on", "ends_on", "holiday_list", "working_days"],
        order_by="starts_on desc",
    )


def session_for(campus, academic_year):
    row = frappe.db.get_value(
        "Daymark Academic Session",
        {"campus": campus, "academic_year": academic_year},
        ["name", "academic_year", "starts_on", "ends_on", "holiday_list", "working_days"],
        as_dict=True,
    )
    require(row, "Choose an academic session configured for this campus.", "NOT_CONFIGURED", 409)
    return row


def calendar_for(campus, day):
    rows = frappe.get_all(
        "Daymark Academic Session",
        filters={"campus": campus, "starts_on": ["<=", day], "ends_on": [">=", day]},
        pluck="holiday_list",
        limit=2,
    )
    require(
        len(rows) == 1,
        "Configure one campus academic calendar covering this date.",
        "NOT_CONFIGURED",
        409,
    )
    return rows[0]


def calendar_index(campus, start, end):
    """Two bounded queries for reporting/transport, independent of class/student count."""
    records = frappe.get_all(
        "Daymark Academic Session",
        filters={"campus": campus, "starts_on": ["<=", end], "ends_on": [">=", start]},
        fields=["starts_on", "ends_on", "holiday_list"],
    )
    holidays = {}
    for row in frappe.get_all(
        "Holiday",
        filters={
            "parent": ["in", [r.holiday_list for r in records] or [""]],
            "holiday_date": ["between", [start, end]],
        },
        fields=["parent", "holiday_date"],
    ):
        holidays.setdefault(row.parent, set()).add(getdate(row.holiday_date))
    index = {}
    for record in records:
        day = max(getdate(start), getdate(record.starts_on))
        until = min(getdate(end), getdate(record.ends_on))
        while day <= until:
            require(day not in index, "Campus academic calendars overlap.", "CONFLICT", 409)
            index[day] = day not in holidays.get(record.holiday_list, set())
            day += timedelta(days=1)
    return index


def new_calendar(campus, year, start, end, working_days):
    holidays = []
    day = start
    while day <= end:
        if day.weekday() not in working_days:
            holidays.append({"holiday_date": day, "description": "Weekly holiday", "weekly_off": 1})
        day += timedelta(days=1)
    return (
        frappe.get_doc(
            {
                "doctype": "Holiday List",
                "holiday_list_name": f"{year[:70]} {campus}",
                "from_date": start,
                "to_date": end,
                "holidays": holidays,
            }
        )
        .insert(ignore_permissions=True)
        .name
    )
