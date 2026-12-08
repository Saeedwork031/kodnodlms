import frappe

from daymark.core.context import accessible_campuses


def is_daymark_user(user=None):
    user = user or frappe.session.user
    return user not in {"Guest", "Administrator"} and bool(
        {"Daymark User", "Daymark Operator"} & set(frappe.get_roles(user))
    )


def protect_upstream_api():
    """Daymark accounts use curated commands, not permissive upstream RPC helpers."""
    user = frappe.session.user
    if user == "Administrator" or (user != "Guest" and not is_daymark_user(user)):
        return
    path = frappe.request.path
    from daymark.identity.support import check_request

    check_request(user, path)
    allowed = {
        "/api/method/login",
        "/api/method/logout",
        "/api/method/frappe.auth.get_logged_user",
    }
    # Frappe dispatches legacy `cmd` before routing /api or website paths.
    # A permitted URL must never carry an unrelated RPC command.
    cmd = frappe.form_dict.get("cmd")
    if cmd and not (
        path == "/api/method/" + str(cmd)
        and (path in allowed or str(cmd).startswith("daymark.api.v1."))
    ):
        frappe.throw("Use your authorized Daymark workspace.", frappe.PermissionError)
    if (
        path.startswith("/api/")
        and path not in allowed
        and not path.startswith("/api/method/daymark.api.v1.")
    ):
        frappe.throw("Use your authorized Daymark workspace.", frappe.PermissionError)
    if path.startswith(("/app", "/desk", "/lms", "/education", "/courses", "/printview")):
        frappe.throw("Use your authorized Daymark workspace.", frappe.PermissionError)


def file_permission(doc, user=None, ptype=None, **kwargs):
    user = user or frappe.session.user
    from daymark.identity.support import is_operator

    if is_operator(user):
        return not doc.is_private
    if user == "Guest":
        return not doc.is_private
    if user == "Administrator" or not is_daymark_user(user):
        return True
    if not doc.is_private:
        return True
    from daymark.onboarding.access import state

    restricted = state()["state"] not in {"Demo", "Active", "Trial"}
    if restricted and doc.attached_to_doctype != "Daymark Report Job":
        return False
    if doc.attached_to_doctype == "Daymark Report Job":
        from daymark.reporting.policies import can_read_file

        return ptype in {"read", "select"} and can_read_file(doc, user)
    if doc.attached_to_doctype == "Daymark Private Document":
        from daymark.documents.services import can_read

        return ptype in {"read", "select"} and can_read(doc, user)
    if doc.attached_to_doctype in {"LMS Assignment Submission", "Daymark Homework"}:
        from daymark.assignments.files import can_read

        return ptype in {"read", "select"} and can_read(doc, user)
    if doc.owner == user and not doc.attached_to_name:
        return ptype in {"read", "write"}
    if doc.attached_to_doctype and doc.attached_to_name:
        meta = frappe.get_meta(doc.attached_to_doctype)
        field = "campus" if meta.has_field("campus") else "custom_daymark_campus"
        if meta.has_field(field):
            campus = frappe.db.get_value(doc.attached_to_doctype, doc.attached_to_name, field)
            # Private files are only exposed through explicit upload/download commands initially.
            return bool(campus in accessible_campuses(user) and doc.owner == user)
    return False


def account_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(scope and doc.company == scope.get("company") and ptype in {"read", "select"})


def account_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    return "`tabAccount`.company = " + frappe.db.escape(scope["company"]) if scope else "1=0"


def item_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and (doc.custom_daymark_campus == scope.get("campus") or doc.name in scope.get("items", []))
        and ptype in {"read", "select"}
    )


def item_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    if not scope:
        return "1=0"
    clause = "`tabItem`.custom_daymark_campus = " + frappe.db.escape(scope["campus"])
    if scope.get("items"):
        clause += (
            " OR `tabItem`.name IN (" + ",".join(frappe.db.escape(i) for i in scope["items"]) + ")"
        )
    return "(" + clause + ")"


def invoice_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.company == scope["company"]
        and doc.custom_daymark_campus == scope["campus"]
        and doc.name in scope.get("invoices", [])
    )


def invoice_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    names = scope.get("invoices", []) if scope else []
    return (
        "`tabSales Invoice`.name in (" + ",".join(frappe.db.escape(name) for name in names) + ")"
        if names
        else "1=0"
    )


def journal_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.company == scope["company"]
        and doc.custom_daymark_campus == scope["campus"]
        and doc.name in scope.get("journals", [])
    )


def journal_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    names = scope.get("journals", []) if scope else []
    return (
        "`tabJournal Entry`.name in (" + ",".join(frappe.db.escape(name) for name in names) + ")"
        if names
        else "1=0"
    )


def purchase_invoice_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.company == scope["company"]
        and doc.custom_daymark_campus == scope["campus"]
        and doc.name in scope.get("purchase_invoices", [])
    )


def purchase_invoice_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    names = scope.get("purchase_invoices", []) if scope else []
    return (
        "`tabPurchase Invoice`.name in (" + ",".join(frappe.db.escape(name) for name in names) + ")"
        if names
        else "1=0"
    )


def customer_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.name == scope.get("customer")
        and doc.custom_daymark_campus == scope["campus"]
    )


def customer_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    return (
        "`tabCustomer`.name = " + frappe.db.escape(scope["customer"])
        if scope and scope.get("customer")
        else "1=0"
    )


def supplier_permission(doc, user=None, ptype=None, **kwargs):
    if not is_daymark_user(user):
        return True
    scope = frappe.flags.get("daymark_account_read")
    return bool(
        scope
        and ptype in {"read", "select"}
        and doc.name == scope.get("supplier")
        and doc.custom_daymark_campus == scope["campus"]
    )


def supplier_query(user=None):
    if not is_daymark_user(user):
        return ""
    scope = frappe.flags.get("daymark_account_read")
    return (
        "`tabSupplier`.name = " + frappe.db.escape(scope["supplier"])
        if scope and scope.get("supplier")
        else "1=0"
    )
