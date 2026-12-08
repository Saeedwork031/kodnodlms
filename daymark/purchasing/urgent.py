"""Explicit expedited-review policy; urgent requests still require another approver."""

import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.core.money import money


def current(campus):
    names = frappe.get_all(
        "Daymark Purchasing Policy",
        filters={"campus": campus, "effective_from": ["<=", today()]},
        pluck="name",
        order_by="effective_from desc, version desc",
        limit=1,
    )
    return frappe.get_doc("Daymark Purchasing Policy", names[0]) if names else None


def approve_policy(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        rows = frappe.get_all(
            "Daymark Purchasing Policy",
            filters={"campus": access.campus},
            fields=["version", "effective_from"],
        )
        version = max((r.version for r in rows), default=0)
        require(
            data.expected_version == version,
            "The policy changed. Reload before approving.",
            "CONFLICT",
            409,
        )
        require(
            data.effective_from >= getdate(today()), "Urgent policies apply today or in the future."
        )
        # Several same-day approvals are versioned; pending requests must use the
        # newest effective policy at independent review.
        require(
            not data.urgent_enabled or data.urgent_limit > 0,
            "Set a positive urgent spending limit.",
        )
        doc = insert_owned(
            "Daymark Purchasing Policy",
            data.model_dump(mode="json", exclude={"idempotency_key", "expected_version"})
            | {"version": version + 1, "approved_by": access.user},
        )
        audit(
            access,
            "purchase.policy_approved",
            doc.doctype,
            doc.name,
            {"version": doc.version, "reason": data.reason},
        )
        return {"policy": doc.name, "version": doc.version}

    return execute(
        access, "purchase.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )


def require_urgent(campus, amount, reason, expected=None):
    policy = current(campus)
    require(
        policy and policy.urgent_enabled,
        "The school has not enabled an urgent-purchasing policy.",
        "NOT_CONFIGURED",
        409,
    )
    require(
        expected is None or policy.name == expected,
        "The urgent policy changed. Reject this request and submit it for review under the current policy.",
        "CONFLICT",
        409,
    )
    require(
        money(amount) <= money(policy.urgent_limit),
        "This urgent request exceeds the approved spending limit.",
    )
    require(
        len(reason) >= 15, "Explain why this purchase needs urgent review (at least 15 characters)."
    )
    return policy.name


def workspace(campus):
    doc = current(campus)
    latest = frappe.get_all(
        "Daymark Purchasing Policy",
        filters={"campus": campus},
        fields=["name", "version", "effective_from", "urgent_enabled", "urgent_limit", "reason"],
        order_by="version desc",
        limit=20,
    )
    return {
        "current": {
            "name": doc.name,
            "version": doc.version,
            "urgent_enabled": doc.urgent_enabled,
            "urgent_limit": doc.urgent_limit,
            "reason": doc.reason,
        }
        if doc
        else None,
        "latest_version": max((r.version for r in latest), default=0),
        "history": latest,
    }
