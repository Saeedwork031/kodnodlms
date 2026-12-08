import frappe

from daymark.core.context import authorize, require_roles
from daymark.core.errors import require

ROLES = {
    "Attendance": {"Owner", "Principal", "Coordinator", "Teacher"},
    "Lectures": {"Owner", "Principal", "Coordinator", "Teacher"},
    "Fees": {"Owner", "Principal", "Accountant", "Cashier"},
    "Collections": {"Owner", "Principal", "Accountant", "Cashier"},
    "Stock": {"Owner", "Principal", "Inventory", "Accountant"},
    "Payroll": {"Owner", "Principal", "HR", "Accountant"},
    "Transport": {"Owner", "Principal", "Transport", "Accountant"},
    "Trial Balance": {"Owner", "Principal", "Accountant"},
}


def authorize_query(query):
    result = []
    for campus in query.campuses:
        access = authorize(campus)
        require_roles(access, *ROLES[query.report])
        require(
            frappe.db.get_value("User", access.user, "enabled"),
            "This report account is disabled.",
            "FORBIDDEN",
            403,
        )
        result.append(access)
    return result


def company_scope(company):
    # Full native trial balance includes unscoped upstream entries. It requires finance
    # access to every campus using the legal company, not just the selected campus.
    campuses = frappe.get_all("Daymark Campus", filters={"company": company}, pluck="name")
    require(campuses, "Company scope is not configured.", "NOT_CONFIGURED", 409)
    for campus in campuses:
        require_roles(authorize(campus), *ROLES["Trial Balance"])


def can_read_file(doc, user):
    if user == "Guest":
        return False
    from daymark.reporting.schemas import ReportQuery

    original = frappe.session.user
    try:
        frappe.set_user(user)
        job = frappe.get_doc("Daymark Report Job", doc.attached_to_name)
        if job.requested_by != user or job.state != "Completed":
            return False
        query = ReportQuery.model_validate(frappe.parse_json(job.query))
        authorize_query(query)
        if query.report == "Trial Balance":
            for company in {
                frappe.db.get_value("Daymark Campus", campus, "company")
                for campus in query.campuses
            }:
                company_scope(company)
        return doc.name == job.result_file
    except Exception:
        return False
    finally:
        frappe.set_user(original)
