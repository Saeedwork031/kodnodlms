"""Verified, owner-assisted recovery with one-use secrets and site-wide scope checks."""

import hashlib
import secrets

import frappe
from frappe.utils import add_to_date, now_datetime
from frappe.utils.password import remove_encrypted_password, update_password

from daymark.core.commands import audit, execute
from daymark.core.context import Access, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def can_recover(actor, campus, user):
    require(
        user not in {actor, "Administrator", "Guest"},
        "Self and owner recovery require the trusted operator's identity-verification procedure.",
        "FORBIDDEN",
        403,
    )
    roles = set(frappe.get_roles(user))
    require(
        "Daymark User" in roles
        and not roles.intersection({"System Manager", "Daymark Operator", "Daymark Owner"}),
        "This privileged account requires trusted operator recovery.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("User", user, "enabled"),
        "This account is unavailable.",
        "NOT_FOUND",
        404,
    )
    memberships = frappe.get_all(
        "Daymark Campus Membership",
        filters={"user": user, "active": 1},
        fields=["campus", "school_role"],
    )
    require(
        any(m.campus == campus for m in memberships),
        "This school member is unavailable.",
        "NOT_FOUND",
        404,
    )
    require(
        all(
            m.school_role != "Owner"
            and frappe.db.exists(
                "Daymark Campus Membership",
                {"campus": m.campus, "user": actor, "school_role": "Owner", "active": 1},
            )
            for m in memberships
        ),
        "Recovery requires an owner responsible for every active campus of this account.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("User", actor, "enabled"),
        "The recovery approver is no longer active.",
        "FORBIDDEN",
        403,
    )


def issue(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.user)
        can_recover(access.user, access.campus, data.user)
        for name in frappe.get_all(
            "Daymark Account Recovery",
            filters={"user": data.user, "state": "Pending"},
            pluck="name",
        ):
            old = frappe.get_doc("Daymark Account Recovery", name)
            old.state = "Revoked"
            save_owned(old)
            remove_encrypted_password(old.doctype, old.name, "recovery_secret")
        token = secrets.token_urlsafe(40)
        doc = insert_owned(
            "Daymark Account Recovery",
            {
                "campus": access.campus,
                "user": data.user,
                "issued_by": access.user,
                "verification_reason": data.verification_reason,
                "expires_at": add_to_date(now_datetime(), hours=1),
                "state": "Pending",
                "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                "recovery_secret": token,
            },
        )
        audit(
            access,
            "identity.recovery_issued",
            doc.doctype,
            doc.name,
            {"user": data.user, "reason": data.verification_reason},
        )
        return {"recovery": doc.name, "delivery": "Manual verified handoff; no email sent"}

    return execute(
        access, "identity.recovery", data.idempotency_key, data.model_dump(mode="json"), action
    )


def link(campus, name):
    access = authorize(campus)
    require_roles(access, "Owner")
    require(
        frappe.db.exists(
            "Daymark Account Recovery",
            {"name": name, "campus": campus, "issued_by": access.user, "state": "Pending"},
        ),
        "Recovery link unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Account Recovery", name)
    can_recover(access.user, campus, doc.user)
    require(doc.expires_at > now_datetime(), "This recovery link has expired.", "CONFLICT", 409)
    audit(access, "identity.recovery_link_viewed", doc.doctype, doc.name)
    return {"path": "/daymark/recover#" + doc.get_password("recovery_secret")}


def consume(data):
    from frappe.core.doctype.user.user import test_password_strength

    from daymark.onboarding.access import check_access

    check_access(set())
    name = frappe.db.get_value(
        "Daymark Account Recovery",
        {"token_hash": hashlib.sha256(data.token.encode()).hexdigest()},
        "name",
    )
    require(name, "This recovery link is unavailable.", "NOT_FOUND", 404)
    target = frappe.db.get_value("Daymark Account Recovery", name, "user")
    frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", target)
    frappe.db.sql("SELECT name FROM `tabDaymark Account Recovery` WHERE name=%s FOR UPDATE", name)
    doc = frappe.get_doc("Daymark Account Recovery", name)
    require(
        doc.state == "Pending" and doc.expires_at > now_datetime(),
        "This recovery link is expired or has already been used.",
        "CONFLICT",
        409,
    )
    can_recover(doc.issued_by, doc.campus, doc.user)
    feedback = test_password_strength(data.password, user_data=(doc.user,))
    require(
        not feedback or feedback.get("feedback", {}).get("password_policy_validation_passed"),
        "Choose a stronger password.",
    )
    update_password(doc.user, data.password, logout_all_sessions=True)
    doc.state, doc.completed_at = "Used", now_datetime()
    save_owned(doc)
    remove_encrypted_password(doc.doctype, doc.name, "recovery_secret")
    audit(
        Access(doc.user, doc.campus, frozenset()),
        "identity.password_recovered",
        doc.doctype,
        doc.name,
    )
    return {"recovered": True, "sign_in_required": True}
