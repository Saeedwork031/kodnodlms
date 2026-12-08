import calendar
import hashlib
import json
from datetime import date

import frappe
from frappe.utils import getdate

from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.employees.policies import approved_contract, policy_on, working_dates


def month_bounds(period):
    try:
        year, month = map(int, period.split("-"))
        start = date(year, month, 1)
        end = date(year, month, calendar.monthrange(year, month)[1])
    except (ValueError, TypeError):
        require(False, "Choose a valid payroll month.")
    require(period == start.strftime("%Y-%m"), "Choose a valid payroll month.")
    return start, end


def period_record(campus, period, create=False):
    month_bounds(period)
    name = frappe.db.get_value("Daymark Staff Period", {"campus": campus, "period": period}, "name")
    if name:
        return frappe.get_doc("Daymark Staff Period", name)
    if create:
        return insert_owned(
            "Daymark Staff Period",
            {"campus": campus, "period": period, "state": "Open", "revision": 0},
        )
    return None


def snapshot(campus, period):
    start, end = month_bounds(period)
    # A policy is fixed for a finalized month; a later version cannot rewrite it.
    policy = policy_on(campus, start)
    dates = working_dates(policy, start, end)
    rows, exceptions = [], []
    profiles = frappe.get_all(
        "Daymark Employee Profile",
        filters={"campus": campus},
        fields=["employee", "exit_date"],
        order_by="employee",
        limit=2000,
    )
    for profile in profiles:
        employee = frappe.get_doc("Employee", profile.employee)
        eligible = [
            d
            for d in dates
            if d >= getdate(employee.date_of_joining)
            and (not profile.exit_date or d <= getdate(profile.exit_date))
        ]
        if not eligible:
            continue
        entries = frappe.get_all(
            "Attendance",
            filters={
                "employee": employee.name,
                "docstatus": 1,
                "attendance_date": ["between", [start, end]],
            },
            fields=[
                "name",
                "attendance_date",
                "status",
                "leave_type",
                "leave_application",
                "working_hours",
                "modified",
            ],
            order_by="attendance_date",
        )
        by_date = {getdate(row.attendance_date): row for row in entries}
        missing = [str(day) for day in eligible if day not in by_date]
        uncontracted = [str(day) for day in eligible if not approved_contract(employee.name, day)]
        if missing:
            exceptions.append(
                {
                    "employee": employee.name,
                    "employee_name": employee.employee_name,
                    "code": "MISSING_ATTENDANCE",
                    "dates": missing,
                }
            )
        if uncontracted:
            exceptions.append(
                {
                    "employee": employee.name,
                    "employee_name": employee.employee_name,
                    "code": "MISSING_CONTRACT",
                    "dates": uncontracted,
                }
            )
        pending = frappe.get_all(
            "Daymark Leave Request",
            filters={
                "campus": campus,
                "employee": employee.name,
                "state": ["in", ["Pending", "Manager Approved"]],
                "from_date": ["<=", end],
                "to_date": [">=", start],
            },
            pluck="from_date",
        )
        if pending:
            exceptions.append(
                {
                    "employee": employee.name,
                    "employee_name": employee.employee_name,
                    "code": "UNREVIEWED_LEAVE",
                    "dates": [str(day) for day in pending],
                }
            )
        leave = frappe.get_all(
            "Daymark Leave Request",
            filters={
                "campus": campus,
                "employee": employee.name,
                "state": "Validated",
                "from_date": ["<=", end],
                "to_date": [">=", start],
            },
            fields=[
                "name",
                "leave_kind",
                "from_date",
                "to_date",
                "requested_days",
                "hours",
                "half_day",
                "half_day_date",
                "leave_application",
            ],
            order_by="from_date, name",
        )
        rows.append(
            {
                "employee": employee.name,
                "employee_name": employee.employee_name,
                "joining_date": str(employee.date_of_joining),
                "exit_date": str(profile.exit_date) if profile.exit_date else None,
                "working_days": len(eligible),
                "missing_days": len(missing),
                "entries": entries,
                "leave": leave,
            }
        )
    payload = {"period": period, "policy": policy.name, "rows": rows, "exceptions": exceptions}
    payload["fingerprint"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()
    return payload
