from decimal import Decimal

import frappe

from daymark.core.context import authorize
from daymark.core.money import money
from daymark.fees.configuration import settings_for

POSTERS = ("Owner", "Principal", "Accountant")


def workspace(campus):
    access = authorize(campus, "fees")
    configured = frappe.db.exists("Daymark Finance Settings", {"campus": campus, "enabled": 1})
    ids = frappe.get_all("Daymark Enrollment", filters={"campus": campus}, pluck="student")
    students = frappe.get_all(
        "Student",
        filters={"name": ["in", ids or [""]]},
        fields=["name", "student_name"],
        order_by="student_name asc",
        limit=500,
    )
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"custom_daymark_campus": campus},
        fields=[
            "name",
            "custom_daymark_student",
            "customer_name",
            "posting_date",
            "due_date",
            "grand_total",
            "outstanding_amount",
            "docstatus",
            "status",
            "is_return",
        ],
        order_by="posting_date desc, creation desc",
        limit=100,
    )
    receipts = frappe.get_all(
        "Payment Entry",
        filters={
            "custom_daymark_campus": campus,
            "docstatus": 1,
            "payment_type": "Receive",
            "party_type": "Customer",
        },
        fields=[
            "name",
            "custom_daymark_student",
            "party_name",
            "paid_amount",
            "posting_date",
            "unallocated_amount",
        ],
        order_by="posting_date desc, creation desc",
        limit=100,
    )
    all_due = frappe.get_all(
        "Sales Invoice",
        filters={"custom_daymark_campus": campus, "docstatus": 1},
        fields=["outstanding_amount"],
    )
    return {
        "configured": bool(configured),
        "can_post": bool(access.roles.intersection(POSTERS)),
        "students": students,
        "invoices": invoices,
        "receipts": receipts,
        "outstanding": str(sum((money(r.outstanding_amount) for r in all_due), Decimal(0))),
        "policy_count": frappe.db.count("Daymark Fee Policy", {"campus": campus}),
        "company": settings_for(campus).company if configured else None,
    }


def policies(campus, student=None):
    from daymark.core.context import require_roles

    access = authorize(campus, "fees")
    require_roles(access, *POSTERS)
    if student:
        from daymark.fees.configuration import scoped_student

        scoped_student(access, student)
    fields = [
        "name",
        "title",
        "school_class",
        "effective_from",
        "effective_to",
        "version",
        "state",
        "billing_calendar",
        "invoice_day",
        "due_day",
        "due_month_offset",
        "proration",
        "manual_discount_limit",
        "sibling_discount",
        "staff_discount",
        "security_treatment",
        "security_waiver",
    ]
    rows = frappe.get_all(
        "Daymark Fee Policy",
        filters={"campus": campus},
        fields=fields,
        order_by="creation desc",
        limit=100,
    )
    for row in rows:
        row["lines"] = frappe.get_all(
            "Daymark Fee Policy Line",
            filters={"parent": row.name},
            fields=[
                "item",
                "label",
                "amount",
                "frequency",
                "billable_months",
                "discountable",
                "category",
                "waivable",
            ],
            order_by="idx asc",
        )
    employees = frappe.get_all(
        "Daymark Employee Profile", filters={"campus": campus}, pluck="employee", limit=500
    )
    return {
        "policies": rows,
        "plans": frappe.get_all(
            "Daymark Fee Plan",
            filters={"campus": campus, **({"student": student} if student else {})},
            fields=[
                "name",
                "student",
                "policy",
                "effective_from",
                "effective_to",
                "discount_percent",
                "discount_reason",
                "discount_kind",
                "sibling",
                "staff_parent",
                "waived_items",
                "revision",
            ],
            limit=500,
        ),
        "classes": frappe.get_all(
            "Daymark Class",
            filters={"campus": campus, "active": 1},
            fields=["name", "class_name"],
            order_by="class_name asc",
        ),
        "employees": frappe.get_all(
            "Employee",
            filters={"name": ["in", employees or [""]]},
            fields=["name", "employee_name"],
            order_by="employee_name asc",
        ),
        "jobs": frappe.get_all(
            "Daymark Billing Job",
            filters={"campus": campus},
            fields=["name", "period", "state", "last_error", "result"],
            order_by="creation desc",
            limit=20,
        ),
    }
