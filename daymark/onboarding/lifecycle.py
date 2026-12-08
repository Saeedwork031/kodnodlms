import frappe
from frappe.utils import add_to_date, now_datetime

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import active_roles, authorize, require_roles, signed_in
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.identity.support import grants, is_operator
from daymark.onboarding.access import state
from daymark.onboarding.modules import requirements, status


def workspace(campus=None):
    user = signed_in()
    roles = active_roles(user, campus) if campus else set()
    support = grants(user, campus) if campus else []
    if campus:
        require(
            roles or support or user == "Administrator",
            "This campus is unavailable.",
            "FORBIDDEN",
            403,
        )
    owner = "Owner" in roles or user == "Administrator"
    service = state()
    operators, history = [], []
    if owner and campus:
        names = frappe.get_all(
            "Has Role", filters={"role": "Daymark Operator", "parenttype": "User"}, pluck="parent"
        )
        operators = frappe.get_all(
            "User",
            filters={"name": ["in", names or [""]], "enabled": 1},
            fields=["name", "full_name"],
            limit=100,
        )
        history = frappe.get_all(
            "Daymark Support Grant",
            filters={"campus": campus},
            fields=[
                "name",
                "operator",
                "granted_by",
                "expires_at",
                "active",
                "reason",
                "revoked_by",
            ],
            order_by="creation desc",
            limit=100,
        )
    return {
        "service": service,
        "can_manage": owner and service["state"] in {"Demo", "Active", "Trial"},
        "can_export": owner and service["export_policy"] == "Owner exports",
        "modules": status(campus)
        if campus and owner and service["state"] in {"Demo", "Active", "Trial"}
        else [],
        "operators": operators,
        "grants": history,
        "classes": frappe.get_all(
            "Daymark Class",
            filters={"campus": campus},
            fields=["name", "class_name", "academic_year"],
            order_by="class_name",
        )
        if owner
        and campus
        and (
            service["state"] in {"Demo", "Active", "Trial"}
            or service["export_policy"] == "Owner exports"
        )
        else [],
        "support_read_only": is_operator(user),
        "support_expires_at": str(max((row.expires_at for row in support), default="")),
        "foundation": "Academic setup, admissions, students, attendance and imports remain available during active service. Other modules can be configured before activation.",
    }


def activate(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        name = stable_id(access.campus, data.module_key, "module-activation")
        existing = frappe.db.get_value(
            "Daymark Module Activation",
            {"campus": access.campus, "module_key": data.module_key},
            "name",
        )
        doc = frappe.get_doc("Daymark Module Activation", existing) if existing else None
        require(
            data.expected_revision == (doc.revision if doc else 0),
            "Module settings changed. Reload before confirming.",
            "CONFLICT",
            409,
        )
        if data.enabled:
            missing = requirements(access.campus, data.module_key)
            require(
                not missing,
                "Complete these prerequisites: " + ", ".join(missing),
                "NOT_CONFIGURED",
                409,
            )
        values = {
            "campus": access.campus,
            "module_key": data.module_key,
            "enabled": int(data.enabled),
            "revision": (doc.revision if doc else 0) + 1,
            "approved_by": access.user,
            "reason": data.reason,
        }
        if doc:
            doc.update(values)
            save_owned(doc)
        else:
            doc = insert_owned("Daymark Module Activation", values, name=name)
        audit(
            access,
            "module.activated" if data.enabled else "module.disabled",
            doc.doctype,
            doc.name,
            {"reason": data.reason, "module": data.module_key},
        )
        return {"module": data.module_key, "enabled": data.enabled, "revision": doc.revision}

    return execute(
        access, "module.activation", data.idempotency_key, data.model_dump(mode="json"), action
    )


def grant_support(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        require(
            data.operator != access.user
            and is_operator(data.operator)
            and frappe.db.get_value("User", data.operator, "enabled"),
            "Choose an enabled operator account provisioned by the platform operator.",
            "FORBIDDEN",
            403,
        )
        require(
            not active_roles(data.operator, access.campus),
            "An operator cannot also hold school membership in this campus.",
            "FORBIDDEN",
            403,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require(
            not grants(data.operator, access.campus),
            "This operator already has an active grant. Revoke it before changing access.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Support Grant",
            {
                "campus": access.campus,
                "operator": data.operator,
                "granted_by": access.user,
                "expires_at": add_to_date(now_datetime(), hours=data.hours),
                "active": 1,
                "reason": data.reason,
            },
        )
        audit(
            access,
            "support.granted",
            doc.doctype,
            doc.name,
            {
                "operator": data.operator,
                "expires_at": str(doc.expires_at),
                "scope": "classroom read-only",
                "reason": data.reason,
            },
        )
        return {"grant": doc.name, "expires_at": str(doc.expires_at)}

    return execute(
        access, "support.grant", data.idempotency_key, data.model_dump(mode="json"), action
    )


def revoke_support(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        require(
            frappe.db.exists(
                "Daymark Support Grant", {"name": data.grant, "campus": access.campus}
            ),
            "This support grant is unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Support Grant", data.grant)
        doc.active, doc.revoked_by = 0, access.user
        save_owned(doc)
        audit(access, "support.revoked", doc.doctype, doc.name, {"reason": data.reason})
        return {"grant": doc.name, "active": False}

    return execute(
        access, "support.revoke", data.idempotency_key, data.model_dump(mode="json"), action
    )
