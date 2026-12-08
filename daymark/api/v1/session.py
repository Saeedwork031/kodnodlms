import frappe
from frappe.sessions import get_csrf_token

from daymark.api.response import endpoint
from daymark.core.context import accessible_campuses, active_roles


@frappe.whitelist(allow_guest=True, methods=["GET"])
@endpoint
def bootstrap():
    user = frappe.session.user
    if user == "Guest":
        return {"authenticated": False, "campuses": []}
    ids = accessible_campuses(user)
    from daymark.identity.access_revision import fingerprint
    from daymark.identity.support import is_operator
    from daymark.onboarding.access import state

    operator = is_operator(user)
    campuses = frappe.get_all(
        "Daymark Campus",
        filters={"name": ["in", ids or [""]], "active": 1},
        fields=[
            "name",
            "campus_name",
            "school_name",
            "academic_year",
            "currency",
            "timezone",
            "is_demo",
            "setup_step",
        ],
        order_by="creation asc",
    )
    for campus in campuses:
        campus["roles"] = (
            ["Support"]
            if operator
            else ["Owner"]
            if user == "Administrator"
            else sorted(active_roles(user, campus.name))
        )
    return {
        "authenticated": True,
        "user": user,
        "full_name": frappe.db.get_value("User", user, "full_name") or user,
        "csrf_token": get_csrf_token(),
        "site": frappe.local.site,
        "access_revision": fingerprint(user),
        "service": state(),
        "support_read_only": operator,
        "campuses": campuses,
        "can_setup": not operator
        and (user == "Administrator" or "Daymark Owner" in frappe.get_roles(user)),
    }
