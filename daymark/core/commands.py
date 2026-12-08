import hashlib
import json
import uuid
from collections.abc import Callable

import frappe

from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def stable_id(*parts):
    return hashlib.sha256(json.dumps(parts, default=str).encode()).hexdigest()[:32]


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def execute(access, operation: str, key: str, payload: dict, action: Callable):
    from daymark.onboarding.access import check_access
    from daymark.onboarding.modules import check_mutation

    require(not access.support_read_only, "Support access is read-only.", "FORBIDDEN", 403)
    check_access(access.roles, operation=operation)
    check_mutation(access, operation)
    require(8 <= len(key) <= 128, "A valid command key is required.")
    name = stable_id(frappe.local.site, access.user, access.campus, operation, key)
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()
    existing = frappe.db.get_value(
        "Daymark Command", name, ["fingerprint", "state", "response"], as_dict=True
    )
    if existing:
        require(
            existing.fingerprint == fingerprint,
            "This command key was used for different input.",
            "CONFLICT",
            409,
        )
        require(
            existing.state == "Completed",
            "This operation is still being saved. Retry shortly.",
            "CONFLICT",
            409,
        )
        return frappe.parse_json(existing.response)
    savepoint = "command_" + uuid.uuid4().hex[:10]
    frappe.db.savepoint(savepoint)
    try:
        command = insert_owned(
            "Daymark Command",
            {
                "campus": access.campus,
                "actor": access.user,
                "operation": operation,
                "fingerprint": fingerprint,
                "state": "Started",
            },
            name=name,
        )
    except frappe.DuplicateEntryError:
        frappe.db.rollback(save_point=savepoint)
        existing = frappe.db.get_value(
            "Daymark Command", name, ["fingerprint", "state", "response"], as_dict=True
        )
        require(
            existing and existing.fingerprint == fingerprint and existing.state == "Completed",
            "This operation is being saved. Retry shortly.",
            "CONFLICT",
            409,
        )
        return frappe.parse_json(existing.response)
    try:
        result = action()
        command.state = "Completed"
        command.response = frappe.as_json(result)
        save_owned(command)
        return result
    except frappe.QueryDeadlockError:
        # MariaDB can abort the complete transaction; its savepoint may no longer
        # exist. Preserve the original retryable error instead of masking it with
        # a missing-savepoint failure.
        frappe.db.rollback()
        raise
    except Exception:
        frappe.db.rollback(save_point=savepoint)
        raise


def audit(access, action, reference_type, reference_name, details=None):
    return insert_owned(
        "Daymark Audit Event",
        {
            "campus": access.campus,
            "actor": access.user,
            "action": action,
            "reference_type": reference_type,
            "reference_name": reference_name,
            "details": frappe.as_json(details or {}),
            "request_id": getattr(frappe.local, "request_id", "") or "",
        },
    )


def enqueue(access, topic, event_key, payload):
    name = stable_id(access.campus, event_key)
    if not frappe.db.exists("Daymark Outbox", name):
        insert_owned(
            "Daymark Outbox",
            {
                "campus": access.campus,
                "event_key": name,
                "topic": topic,
                "payload": frappe.as_json(payload),
                "state": "Pending",
                "attempts": 0,
            },
            name=name,
        )
