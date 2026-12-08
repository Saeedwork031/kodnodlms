"""Trusted, local operator commands. No whitelisted or school-facing entry point."""

from datetime import date
from typing import Literal

import frappe
from pydantic import Field, model_validator

from daymark.core.commands import fingerprint, stable_id
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.schemas import Input
from daymark.onboarding.access import state


class ServiceChange(Input):
    idempotency_key: str = Field(min_length=8, max_length=128)
    expected_revision: int = Field(ge=0)
    state: Literal["Trial", "Active", "Suspended", "Closed"]
    plan_name: str = Field(min_length=3, max_length=140)
    trial_ends_on: date | None = None
    export_policy: Literal["Owner exports", "No access"]
    reason: str = Field(min_length=10, max_length=500)
    operator_reference: str = Field(min_length=5, max_length=140)

    @model_validator(mode="after")
    def trial_end(self):
        if self.state == "Trial" and not self.trial_ends_on:
            raise ValueError("Trial access requires an explicit end date.")
        return self


def require_local_operator():
    require(
        frappe.session.user == "Administrator" and not getattr(frappe.local, "request", None),
        "This action requires the trusted local operator console.",
        "FORBIDDEN",
        403,
    )


def change_service(data: ServiceChange):
    require_local_operator()
    values = data.model_dump(mode="json")
    name = stable_id(frappe.local.site, "service-change", data.idempotency_key)
    digest = fingerprint(values)
    # Serialize initial configuration as well as subsequent transitions.
    frappe.db.sql("SELECT name FROM `tabDocType` WHERE name='Daymark Service Account' FOR UPDATE")
    existing = frappe.db.get_value(
        "Daymark Service Event", name, ["fingerprint", "result"], as_dict=True
    )
    if existing:
        require(
            existing.fingerprint == digest,
            "This operator key was used for different input.",
            "CONFLICT",
            409,
        )
        return frappe.parse_json(existing.result)
    previous = state()
    require(
        data.expected_revision == previous["revision"],
        "Service state changed. Read the current revision before retrying.",
        "CONFLICT",
        409,
    )
    account = {
        key: values[key]
        for key in (
            "state",
            "plan_name",
            "trial_ends_on",
            "export_policy",
            "reason",
            "operator_reference",
        )
    }
    account.update(enforce_modules=1, revision=previous["revision"] + 1)
    if frappe.db.exists("Daymark Service Account", "school"):
        doc = frappe.get_doc("Daymark Service Account", "school")
        doc.update(account)
        save_owned(doc)
    else:
        insert_owned("Daymark Service Account", account, name="school")
    result = state()
    insert_owned(
        "Daymark Service Event",
        {
            "operator_reference": data.operator_reference,
            "reason": data.reason,
            "fingerprint": digest,
            "previous": frappe.as_json(previous),
            "result": frappe.as_json(result),
        },
        name=name,
    )
    return result


def owner_invitation(campus, email, full_name, job_key):
    import hashlib
    import secrets

    from frappe.utils import add_to_date, now_datetime, validate_email_address

    require_local_operator()
    email = email.lower()
    validate_email_address(email, throw=True)
    name = stable_id(frappe.local.site, campus, email, job_key, "initial-owner")
    if frappe.db.exists("Daymark Invitation", name):
        doc = frappe.get_doc("Daymark Invitation", name)
        return {
            "invitation": name,
            "state": doc.state,
            "path": "/daymark/accept#" + doc.get_password("invite_secret")
            if doc.state == "Pending"
            else None,
        }
    require(
        not frappe.db.exists("User", email),
        "Initial owner identity already exists; review it instead of replacing it.",
        "CONFLICT",
        409,
    )
    require(
        frappe.db.exists(
            "Daymark Campus Membership",
            {"campus": campus, "user": "Administrator", "school_role": "Owner", "active": 1},
        ),
        "Initial campus provisioning is incomplete.",
        "NOT_CONFIGURED",
        409,
    )
    frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": full_name,
            "enabled": 1,
            "send_welcome_email": 0,
            "roles": [{"role": "Daymark User"}],
        }
    ).insert(ignore_permissions=True)
    token = secrets.token_urlsafe(40)
    insert_owned(
        "Daymark Invitation",
        {
            "campus": campus,
            "invited_user": email,
            "school_role": "Owner",
            "state": "Pending",
            "expires_at": add_to_date(now_datetime(), days=7),
            "token_hash": hashlib.sha256(token.encode()).hexdigest(),
            "invite_secret": token,
            "creates_identity": 1,
            "invited_by": "Administrator",
        },
        name=name,
    )
    from daymark.core.commands import audit
    from daymark.core.context import Access

    audit(
        Access("Administrator", campus, frozenset({"Owner"})),
        "owner.invited",
        "Daymark Invitation",
        name,
        {"job": job_key},
    )
    return {"invitation": name, "state": "Pending", "path": "/daymark/accept#" + token}
