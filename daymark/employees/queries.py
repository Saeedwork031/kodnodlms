import frappe

from daymark.core.context import authorize
from daymark.employees.policies import profile


def workspace(campus):
    access = authorize(campus, "people")
    profiles = frappe.get_all(
        "Daymark Employee Profile",
        filters={"campus": access.campus},
        fields=["name", "employee", "user", "manager", "revision", "exit_date", "access_revoked"],
        order_by="creation desc",
        limit=500,
    )
    for row in profiles:
        row.update(
            frappe.db.get_value(
                "Employee",
                row.employee,
                ["employee_name", "employee_number", "date_of_joining"],
                as_dict=True,
            )
        )
    return {
        "employees": profiles,
        "policies": frappe.get_all(
            "Daymark Staff Policy",
            filters={"campus": campus},
            fields=[
                "name",
                "title",
                "effective_from",
                "daily_hours",
                "leave_year_start_month",
                "annual_paid_days",
                "proration",
                "deposit_percent",
                "deposit_cap",
            ],
            order_by="effective_from desc",
            limit=100,
        ),
        "members": frappe.get_all(
            "Daymark Campus Membership",
            filters={"campus": campus, "active": 1},
            fields=["user", "school_role"],
            order_by="user",
            limit=500,
        ),
        "genders": frappe.get_all("Gender", pluck="name", order_by="name"),
    }


def detail(campus, employee):
    access = authorize(campus, "people")
    record = profile(access.campus, employee)
    native = frappe.db.get_value(
        "Employee",
        employee,
        ["name", "employee_name", "employee_number", "date_of_birth", "gender", "date_of_joining"],
        as_dict=True,
    )
    return {
        "employee": native
        | {
            key: record.get(key)
            for key in ["user", "manager", "revision", "exit_date", "exit_reason", "access_revoked"]
        },
        "contracts": frappe.get_all(
            "Daymark Contract",
            filters={"campus": campus, "employee": employee},
            fields=[
                "name",
                "kind",
                "effective_from",
                "effective_to",
                "basic_salary",
                "probation_until",
                "terms",
                "state",
                "revision",
                "proposed_by",
                "approved_by",
            ],
            order_by="effective_from desc, creation desc",
            limit=100,
        ),
    }
