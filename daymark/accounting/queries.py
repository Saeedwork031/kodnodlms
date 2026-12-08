import frappe

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.fees.configuration import settings_for


def workspace(campus):
    access = authorize(campus, "accounting")
    config = settings_for(campus)
    policies = frappe.get_all(
        "Daymark Accounting Policy",
        filters={"campus": campus},
        fields=[
            "name",
            "version",
            "principal_limit",
            "approval_days",
            "journal_accounts",
            "opening_account",
            "reason",
        ],
        order_by="version desc",
        limit=1,
    )
    policy = policies[0] if policies else None
    if policy:
        policy.journal_accounts = frappe.parse_json(policy.journal_accounts)
    accounts = frappe.get_all(
        "Account",
        filters={
            "company": config.company,
            "disabled": 0,
            "is_group": 0,
            "account_currency": "PKR",
        },
        fields=["name", "account_name", "root_type", "account_type"],
        order_by="name asc",
        limit=500,
    )
    student_ids = sorted(
        set(frappe.get_all("Daymark Enrollment", filters={"campus": campus}, pluck="student"))
    )
    students = [frappe._dict(student=name) for name in student_ids[:500]]
    names = {
        row.name: row.student_name
        for row in frappe.get_all(
            "Student",
            filters={"name": ["in", [r.student for r in students] or [""]]},
            fields=["name", "student_name"],
        )
    }
    for row in students:
        row.student_name = names.get(row.student, row.student)
    requests = frappe.get_all(
        "Daymark Finance Request",
        filters={"campus": campus},
        fields=[
            "name",
            "kind",
            "source_reference",
            "state",
            "amount",
            "student",
            "revision",
            "requested_by",
            "approved_by",
            "document_type",
            "document_name",
            "expires_at",
            "creation",
        ],
        order_by="creation desc",
        limit=100,
    )
    return {
        "policy": policy,
        "company": config.company,
        "can_configure": "Owner" in access.roles,
        "can_approve": bool(access.roles & {"Owner", "Principal"}),
        "requests": requests,
        "accounts": accounts,
        "students": students,
        "bank_configured": bool(config.bank_account),
        "cash_account": config.cash_account,
        "income_account": config.income_account,
    }


def detail(campus, request):
    authorize(campus, "accounting")
    require(
        frappe.db.exists("Daymark Finance Request", {"name": request, "campus": campus}),
        "This request is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Finance Request", request)
    values = {
        field: doc.get(field)
        for field in [
            "name",
            "kind",
            "state",
            "amount",
            "revision",
            "requested_by",
            "approved_by",
            "decision_reason",
            "document_type",
            "document_name",
            "expires_at",
            "policy",
        ]
    }
    values["entry"] = frappe.parse_json(doc.payload)
    values["result"] = frappe.parse_json(doc.result) if doc.result else None
    return values


def student_balances(campus, student):
    from daymark.fees.configuration import scoped_student

    access = authorize(campus, "accounting")
    scoped_student(access, student)
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": 1,
            "outstanding_amount": ["!=", 0],
        },
        fields=["name", "posting_date", "is_return", "outstanding_amount"],
        limit=200,
    )
    advances = frappe.get_all(
        "Payment Entry",
        filters={
            "custom_daymark_campus": campus,
            "custom_daymark_student": student,
            "docstatus": 1,
            "payment_type": "Receive",
            "party_type": "Customer",
            "unallocated_amount": [">", 0],
        },
        fields=["name", "posting_date", "unallocated_amount"],
        limit=200,
    )
    return {"invoices": invoices, "advances": advances}
