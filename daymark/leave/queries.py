from decimal import Decimal

import frappe
from frappe.utils import today

from daymark.core.context import authorize
from daymark.core.errors import DomainError
from daymark.employees.policies import leave_year, policy_on
from daymark.integrations.hrms.access import employee_read


def balance(campus, employee):
    try:
        policy = policy_on(campus, today())
    except DomainError as error:
        if error.code != "NOT_CONFIGURED":
            raise
        return {"configured": False}
    start, end = leave_year(policy, today())
    allocation_name = frappe.db.get_value(
        "Daymark Leave Entitlement",
        {"campus": campus, "employee": employee, "year_start": start},
        "allocation",
    )
    allocated = available = Decimal(str(policy.annual_paid_days))
    if allocation_name:
        from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

        allocation = frappe.get_doc("Leave Allocation", allocation_name)
        allocated = Decimal(str(allocation.total_leaves_allocated))
        with employee_read(campus, employee):
            available = Decimal(
                str(
                    get_leave_balance_on(
                        employee,
                        allocation.leave_type,
                        today(),
                        end,
                        consider_all_leaves_in_the_allocation_period=True,
                    )
                )
            )
    reserved = sum(
        (
            Decimal(str(value))
            for value in frappe.get_all(
                "Daymark Leave Request",
                filters={
                    "campus": campus,
                    "employee": employee,
                    "leave_kind": "Paid",
                    "state": ["in", ["Pending", "Manager Approved"]],
                    "from_date": ["between", [start, end]],
                },
                pluck="requested_days",
            )
        ),
        Decimal(0),
    )
    return {
        "configured": True,
        "year_start": str(start),
        "year_end": str(end),
        "allocated": str(allocated),
        "used": str(allocated - available),
        "reserved": str(reserved),
        "available": str(available - reserved),
    }


def workspace(campus):
    access = authorize(campus)
    hr = bool(access.roles & {"Owner", "Principal", "HR"})
    profiles = frappe.get_all(
        "Daymark Employee Profile",
        filters={"campus": campus},
        fields=["employee", "user", "manager"],
        order_by="employee",
        limit=2000,
    )
    assigned = set(
        frappe.get_all(
            "Daymark Leave Request",
            filters={"campus": campus, "manager": access.user, "state": "Pending"},
            pluck="employee",
        )
    )
    visible = [
        row
        for row in profiles
        if hr or access.user in {row.user, row.manager} or row.employee in assigned
    ]
    names = [row.employee for row in visible]
    history_names = {
        row.employee for row in profiles if hr or access.user in {row.user, row.manager}
    }
    rows = (
        frappe.get_all(
            "Daymark Leave Request",
            filters={"campus": campus, "employee": ["in", names]},
            fields=[
                "name",
                "employee",
                "leave_kind",
                "from_date",
                "to_date",
                "half_day",
                "half_day_date",
                "hours",
                "requested_days",
                "reason",
                "state",
                "revision",
                "requested_by",
                "manager",
                "manager_approved_by",
                "validated_by",
                "leave_application",
            ],
            order_by="creation desc",
            limit=200,
        )
        if names
        else []
    )
    employees = [
        {
            "employee": row.employee,
            "employee_name": frappe.db.get_value("Employee", row.employee, "employee_name"),
            "user": row.user,
            "manager": row.manager,
            "can_request": hr or access.user == row.user,
            "balance": balance(campus, row.employee)
            if row.employee in history_names
            else {"configured": False},
        }
        for row in visible
    ]
    rows = [
        row
        for row in rows
        if row.employee in history_names or (row.manager == access.user and row.state == "Pending")
    ]
    for row in rows:
        row.employee_name = next(
            item["employee_name"] for item in employees if item["employee"] == row.employee
        )
    return {"employees": employees, "requests": rows, "can_validate": hr}
