"""School-owner recovery from the trusted local console only; never an RPC."""

import hashlib
import hmac
import json

import frappe
from pydantic import Field, SecretStr

from daymark.core.commands import stable_id
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.schemas import Input
from daymark.onboarding.operator import require_local_operator


class OwnerRecovery(Input):
    user: str = Field(min_length=5, max_length=140)
    password: SecretStr = Field(min_length=12, max_length=72)
    idempotency_key: str = Field(min_length=16, max_length=128)
    operator_reference: str = Field(min_length=5, max_length=140)
    verification_reference: str = Field(min_length=20, max_length=500)


def recover(data):
    from frappe.core.doctype.user.user import test_password_strength
    from frappe.utils.password import remove_encrypted_password, update_password

    require_local_operator()
    frappe.db.sql("SELECT name FROM `tabUser` WHERE name=%s FOR UPDATE", data.user)
    roles = set(frappe.get_roles(data.user))
    require(
        data.user not in {"Administrator", "Guest"}
        and "Daymark Owner" in roles
        and not roles.intersection({"System Manager", "Daymark Operator"}),
        "This procedure is limited to school-owner accounts.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("User", data.user, "enabled"),
        "Disabled accounts require a separate access review.",
        "FORBIDDEN",
        403,
    )
    campuses = frappe.get_all(
        "Daymark Campus Membership",
        filters={"user": data.user, "school_role": "Owner", "active": 1},
        pluck="campus",
    )
    require(campuses, "This account has no active school-owner membership.", "FORBIDDEN", 403)
    payload = data.model_dump(mode="json", exclude={"password"}) | {
        "password": data.password.get_secret_value()
    }
    # A keyed digest permits changed-payload detection without storing a password
    # or an offline-checkable password hash in the audit record.
    digest = hmac.new(
        frappe.conf.encryption_key.encode(),
        json.dumps(payload, sort_keys=True).encode(),
        hashlib.sha256,
    ).hexdigest()
    name = stable_id(frappe.local.site, "owner-recovery", data.idempotency_key)
    previous = frappe.db.get_value("Daymark Audit Event", name, "details")
    if previous:
        require(
            frappe.parse_json(previous)["fingerprint"] == digest,
            "This recovery reference was used with different input.",
            "CONFLICT",
            409,
        )
        return {"recovered": True, "sessions_revoked": True}
    feedback = test_password_strength(data.password.get_secret_value(), user_data=(data.user,))
    require(
        not feedback or feedback.get("feedback", {}).get("password_policy_validation_passed"),
        "Choose a stronger password.",
    )
    update_password(data.user, data.password.get_secret_value(), logout_all_sessions=True)
    for record in frappe.get_all(
        "Daymark Account Recovery", filters={"user": data.user, "state": "Pending"}, pluck="name"
    ):
        doc = frappe.get_doc("Daymark Account Recovery", record)
        doc.state = "Revoked"
        save_owned(doc)
        remove_encrypted_password(doc.doctype, doc.name, "recovery_secret")
    for index, campus in enumerate(sorted(set(campuses))):
        insert_owned(
            "Daymark Audit Event",
            {
                "campus": campus,
                "actor": "Administrator",
                "action": "identity.owner_recovered",
                "reference_type": "User",
                "reference_name": data.user,
                "details": frappe.as_json(
                    {
                        "operator_reference": data.operator_reference,
                        "verification_reference": data.verification_reference,
                        "fingerprint": digest,
                    }
                ),
            },
            name=name if index == 0 else stable_id(name, campus),
        )
    return {"recovered": True, "sessions_revoked": True}
