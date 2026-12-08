"""Public attendance import contract. Imports add days; corrections stay reviewed."""

import frappe
from frappe.utils import getdate, today

from daymark.core.errors import require
from daymark.employees.policies import policy_on, profile, require_open_period, working_dates
from daymark.staff_attendance.policies import period_record
from daymark.staff_attendance.schemas import MarkCommand
from daymark.staff_attendance.services import mark


def validate(campus, values):
    day = getdate(values["attendance_date"])
    record = profile(campus, values["employee"])
    employee = frappe.get_doc("Employee", values["employee"])
    require(day <= getdate(today()), "Future attendance cannot be imported.")
    require(
        getdate(employee.date_of_joining) <= day
        and (not record.exit_date or day <= getdate(record.exit_date)),
        "Attendance must fall within employment dates.",
    )
    require_open_period(campus, day)
    require(working_dates(policy_on(campus, day), day, day), "This date is a staff holiday.")
    require(
        not frappe.db.exists(
            "Attendance", {"employee": employee.name, "attendance_date": day, "docstatus": 1}
        ),
        "This workday already exists. Use the reviewed correction workflow.",
        "CONFLICT",
        409,
    )
    leaves = frappe.get_all(
        "Daymark Leave Request",
        filters={
            "employee": employee.name,
            "state": "Validated",
            "from_date": ["<=", day],
            "to_date": [">=", day],
        },
        fields=["hours"],
    )
    require(not any(not row.hours for row in leaves), "This date is controlled by validated leave.")
    require(
        not leaves or values["status"] == "Present",
        "Hourly leave requires verified attendance for remaining hours.",
    )


def accept(campus, values, key):
    validate(campus, values)
    period = period_record(campus, values["attendance_date"][:7])
    mark(
        MarkCommand(
            campus=campus,
            idempotency_key="import-staff:" + key,
            attendance_date=values["attendance_date"],
            expected_revision=period.revision if period else 0,
            entries=[{"employee": values["employee"], "status": values["status"]}],
            reason=values["reason"],
        )
    )
    return frappe.db.get_value(
        "Attendance",
        {
            "employee": values["employee"],
            "attendance_date": values["attendance_date"],
            "docstatus": 1,
        },
        "name",
    )
