import frappe
from frappe.utils import now_datetime

ROLE = "Daymark Operator"
READ_METHODS = {
    "session.bootstrap",
    "lifecycle.workspace",
    "school.classes",
    "school.overview",
    "school.roster",
    "attendance.register",
    "attendance.monthly",
}


def is_operator(user):
    return user not in {"Guest", "Administrator"} and ROLE in frappe.get_roles(user)


def grants(user, campus=None):
    if (
        not frappe.db.exists("DocType", "Daymark Support Grant")
        or not is_operator(user)
        or not frappe.db.get_value("User", user, "enabled")
    ):
        return []
    return frappe.get_all(
        "Daymark Support Grant",
        filters={
            "operator": user,
            "active": 1,
            "expires_at": [">", now_datetime()],
            **({"campus": campus} if campus else {}),
        },
        fields=["name", "campus", "expires_at"],
    )


def check_request(user, path):
    if not is_operator(user):
        return
    if path in {
        "/api/method/login",
        "/api/method/logout",
        "/api/method/frappe.auth.get_logged_user",
    } or not path.startswith("/api/"):
        return
    method = path.removeprefix("/api/method/daymark.api.v1.")
    if frappe.request.method != "GET" or method not in READ_METHODS:
        frappe.throw(
            "Operator support permits only approved classroom reads.", frappe.PermissionError
        )
