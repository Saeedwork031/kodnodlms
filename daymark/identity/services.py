import hashlib
import secrets

import frappe
from frappe.sessions import clear_sessions
from frappe.utils import add_to_date, now_datetime, validate_email_address
from frappe.utils.password import has_password, update_password

from daymark.core.commands import audit, execute
from daymark.core.context import Access, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def invite(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        email = data.email.lower()
        validate_email_address(email, throw=True)
        require(
            email != access.user,
            "You cannot invite yourself or change your own permissions.",
            "FORBIDDEN",
            403,
        )
        require(
            not frappe.db.exists(
                "Daymark Campus Membership",
                {
                    "campus": access.campus,
                    "user": email,
                    "school_role": data.school_role,
                    "active": 1,
                },
            ),
            "This person already has the selected campus role.",
            "CONFLICT",
            409,
        )
        existing = frappe.db.exists("User", email)
        if not existing:
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": email,
                    "first_name": data.full_name,
                    "enabled": 1,
                    "send_welcome_email": 0,
                    "roles": [{"role": "Daymark User"}],
                }
            ).insert(ignore_permissions=True)
        else:
            require(
                "Daymark User" in frappe.get_roles(email),
                "This account is managed outside Daymark. Ask the platform operator to review it.",
                "FORBIDDEN",
                403,
            )
        frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", email)
        require(
            not frappe.db.exists(
                "Daymark Invitation",
                {
                    "campus": access.campus,
                    "invited_user": email,
                    "school_role": data.school_role,
                    "state": "Pending",
                    "expires_at": [">", now_datetime()],
                },
            ),
            "A valid invitation already exists. Open it or revoke it first.",
            "CONFLICT",
            409,
        )
        token = secrets.token_urlsafe(40)
        doc = insert_owned(
            "Daymark Invitation",
            {
                "campus": access.campus,
                "invited_user": email,
                "school_role": data.school_role,
                "state": "Pending",
                "expires_at": add_to_date(now_datetime(), days=7),
                "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                "invite_secret": token,
                "creates_identity": int(not existing),
                "invited_by": access.user,
            },
        )
        audit(access, "identity.invited", doc.doctype, doc.name, {"role": data.school_role})
        return {
            "invitation": doc.name,
            "delivery": "Manual link — email provider is not configured",
        }

    return execute(
        access, "identity.invite", data.idempotency_key, data.model_dump(mode="json"), action
    )


def invitation_link(campus, name):
    access = authorize(campus)
    require_roles(access, "Owner")
    require(
        frappe.db.exists(
            "Daymark Invitation", {"name": name, "campus": campus, "state": "Pending"}
        ),
        "This invitation is unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Invitation", name)
    require(doc.expires_at > now_datetime(), "This invitation has expired.", "CONFLICT", 409)
    audit(access, "invitation.link_viewed", doc.doctype, doc.name)
    return {"path": "/daymark/accept#" + doc.get_password("invite_secret")}


def lookup(token):
    from daymark.onboarding.access import check_access

    check_access(set())
    require(30 <= len(token) <= 200, "This invitation is unavailable.", "NOT_FOUND", 404)
    name = frappe.db.get_value(
        "Daymark Invitation", {"token_hash": hashlib.sha256(token.encode()).hexdigest()}, "name"
    )
    require(name, "This invitation is unavailable.", "NOT_FOUND", 404)
    doc = frappe.get_doc("Daymark Invitation", name)
    require(
        doc.state == "Pending" and doc.expires_at > now_datetime(),
        "This invitation is expired or has already been used.",
        "CONFLICT",
        409,
    )
    # Inviter must still be authorized when the invitation is consumed.
    require(
        frappe.db.exists(
            "Daymark Campus Membership",
            {"campus": doc.campus, "user": doc.invited_by, "school_role": "Owner", "active": 1},
        ),
        "This invitation is no longer available.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("Daymark Campus", doc.campus, "active"),
        "This campus is unavailable.",
        "FORBIDDEN",
        403,
    )
    return doc


def invitation_info(token):
    doc = lookup(token)
    return {
        "school_name": frappe.db.get_value("Daymark Campus", doc.campus, "school_name"),
        "campus_name": frappe.db.get_value("Daymark Campus", doc.campus, "campus_name"),
        "role": doc.school_role,
        "needs_password": bool(doc.creates_identity and not has_password(doc.invited_user)),
        "signed_in_as_invitee": frappe.session.user == doc.invited_user,
    }


def accept(data):
    doc = lookup(data.token)
    frappe.db.sql("SELECT name FROM `tabDaymark Invitation` WHERE name=%s FOR UPDATE", doc.name)
    doc.reload()
    require(doc.state == "Pending", "This invitation has already been used.", "CONFLICT", 409)
    user = doc.invited_user
    if doc.creates_identity and not has_password(user):
        require(data.password, "Choose a password of at least 12 characters.")
        from frappe.core.doctype.user.user import test_password_strength

        feedback = test_password_strength(data.password, user_data=(user,))
        require(
            not feedback or feedback.get("feedback", {}).get("password_policy_validation_passed"),
            "Choose a stronger password.",
        )
        update_password(user, data.password, logout_all_sessions=True)
    else:
        require(
            frappe.session.user == user,
            "Sign in to your existing account before accepting this invitation.",
            "UNAUTHENTICATED",
            401,
        )
        require(not data.password, "Your existing password is not changed by a campus invitation.")
    membership = frappe.db.get_value(
        "Daymark Campus Membership",
        {"campus": doc.campus, "user": user, "school_role": doc.school_role},
        "name",
    )
    if membership:
        member = frappe.get_doc("Daymark Campus Membership", membership)
        member.active = 1
        save_owned(member)
    else:
        insert_owned(
            "Daymark Campus Membership",
            {"campus": doc.campus, "user": user, "school_role": doc.school_role, "active": 1},
        )
    doc.state = "Accepted"
    if doc.school_role == "Owner":
        # Only the trusted provisioning command can issue an Owner invitation.
        require(doc.invited_by == "Administrator", "Invalid owner invitation.", "FORBIDDEN", 403)
        account = frappe.get_doc("User", user)
        account.flags.ignore_permissions = True
        account.add_roles("Daymark Owner")
    doc.accepted_at = now_datetime()
    save_owned(doc)
    from frappe.utils.password import remove_encrypted_password

    remove_encrypted_password(doc.doctype, doc.name, "invite_secret")
    audit(
        Access(user, doc.campus, frozenset({doc.school_role})),
        "invitation.accepted",
        doc.doctype,
        doc.name,
    )
    return {"accepted": True, "sign_in_required": frappe.session.user != user}


def membership(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        require(
            frappe.db.exists(
                "Daymark Campus Membership", {"name": data.membership, "campus": access.campus}
            ),
            "This membership is unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Campus Membership", data.membership)
        require(
            doc.user != access.user and doc.school_role != "Owner",
            "Owner and self permissions require an independent operator review.",
            "FORBIDDEN",
            403,
        )
        doc.active = int(data.active)
        save_owned(doc)
        clear_sessions(user=doc.user, force=True)
        audit(
            access,
            "membership.changed",
            doc.doctype,
            doc.name,
            {"active": doc.active, "reason": data.reason},
        )
        return {"membership": doc.name, "active": doc.active}

    return execute(
        access, "identity.membership", data.idempotency_key, data.model_dump(mode="json"), action
    )


def link_student(data):
    access = authorize(data.campus)
    require_roles(access, "Owner", "Principal")

    def action():
        require(
            frappe.db.exists(
                "Daymark Enrollment", {"campus": access.campus, "student": data.student}
            ),
            "This student is unavailable.",
            "NOT_FOUND",
            404,
        )
        require(
            frappe.db.exists(
                "Daymark Campus Membership",
                {"campus": access.campus, "user": data.user, "school_role": data.kind, "active": 1},
            ),
            "This person must accept the matching campus role first.",
        )
        if data.kind == "Guardian":
            require(
                data.guardian
                and frappe.db.exists(
                    "Student Guardian", {"parent": data.student, "guardian": data.guardian}
                ),
                "Choose a guardian recorded on this student.",
            )
            guardian = frappe.get_doc("Guardian", data.guardian)
            require(
                guardian.custom_daymark_campus == access.campus
                and (guardian.email_address or "").lower() == data.user.lower(),
                "Guardian email and verified account must match.",
            )
            doctype = "Daymark Guardian Link"
            filters = {"campus": access.campus, "student": data.student, "guardian_user": data.user}
            values = {**filters, "verified": int(data.verified), "verified_by": access.user}
        else:
            require(
                (frappe.db.get_value("Student", data.student, "student_email_id") or "").lower()
                == data.user.lower(),
                "Student email and verified account must match.",
            )
            doctype = "Daymark Student User"
            filters = {"campus": access.campus, "student": data.student}
            values = {
                **filters,
                "user": data.user,
                "active": int(data.verified),
                "verified_by": access.user,
            }
        name = frappe.db.get_value(doctype, filters, "name")
        if name:
            doc = frappe.get_doc(doctype, name)
            doc.update(values)
            save_owned(doc)
        else:
            doc = insert_owned(doctype, values)
        clear_sessions(user=data.user, force=True)
        audit(
            access,
            "identity.link_verified" if data.verified else "identity.link_revoked",
            doctype,
            doc.name,
            {"reason": data.reason},
        )
        return {"link": doc.name, "verified": data.verified}

    return execute(
        access, "identity.student_link", data.idempotency_key, data.model_dump(mode="json"), action
    )


def workspace(campus):
    access = authorize(campus)
    require_roles(access, "Owner")
    members = frappe.get_all(
        "Daymark Campus Membership",
        filters={"campus": campus},
        fields=["name", "user", "school_role", "active"],
    )
    for row in members:
        row["full_name"] = frappe.db.get_value("User", row.user, "full_name")
    return {
        "members": members,
        "invitations": frappe.get_all(
            "Daymark Invitation",
            filters={"campus": campus},
            fields=["name", "invited_user", "school_role", "state", "expires_at"],
            order_by="creation desc",
            limit=100,
        ),
    }


def revoke_invitation(data):
    access = authorize(data.campus)
    require_roles(access, "Owner")

    def action():
        require(
            frappe.db.exists(
                "Daymark Invitation", {"name": data.invitation, "campus": access.campus}
            ),
            "Invitation unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Invitation` WHERE name=%s FOR UPDATE", data.invitation
        )
        doc = frappe.get_doc("Daymark Invitation", data.invitation)
        require(
            doc.state == "Pending", "Only a pending invitation can be revoked.", "CONFLICT", 409
        )
        doc.state = "Revoked"
        save_owned(doc)
        from frappe.utils.password import remove_encrypted_password

        remove_encrypted_password(doc.doctype, doc.name, "invite_secret")
        audit(access, "invitation.revoked", doc.doctype, doc.name, {"reason": data.reason})
        return {"invitation": doc.name, "state": doc.state}

    return execute(
        access,
        "identity.revoke_invitation",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )
