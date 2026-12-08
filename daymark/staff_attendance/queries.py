import frappe
from frappe.utils import getdate

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.employees.policies import policy_on, working_dates
from daymark.staff_attendance.policies import period_record, snapshot


def register(campus, attendance_date):
    access = authorize(campus, "people")
    try:
        day = getdate(attendance_date)
    except (ValueError, TypeError):
        require(False, "Choose a valid attendance date.")
    policy = policy_on(campus, day)
    record = period_record(campus, str(day)[:7])
    entries = []
    for row in frappe.get_all(
        "Daymark Employee Profile",
        filters={"campus": access.campus},
        fields=["employee", "exit_date"],
        order_by="employee",
    ):
        employee = frappe.db.get_value(
            "Employee", row.employee, ["employee_name", "date_of_joining"], as_dict=True
        )
        if getdate(employee.date_of_joining) > day or (
            row.exit_date and getdate(row.exit_date) < day
        ):
            continue
        attendance = frappe.db.get_value(
            "Attendance",
            {"employee": row.employee, "attendance_date": day, "docstatus": 1},
            ["name", "status", "working_hours", "leave_application"],
            as_dict=True,
        )
        entries.append(
            {
                "employee": row.employee,
                "employee_name": employee.employee_name,
                "attendance": attendance,
                "status": attendance.status if attendance else None,
            }
        )
    return {
        "date": str(day),
        "revision": record.revision if record else 0,
        "state": record.state if record else "Open",
        "holiday": not bool(working_dates(policy, day, day)),
        "entries": entries,
    }


def month(campus, period):
    authorize(campus, "people")
    record = period_record(campus, period)
    value = (
        frappe.parse_json(record.snapshot)
        if record and record.state != "Open"
        else snapshot(campus, period)
    )
    return value | {
        "state": record.state if record else "Open",
        "revision": record.revision if record else 0,
        "finalized_by": record.finalized_by if record else None,
    }
