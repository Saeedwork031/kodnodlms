"""Transactional in-app delivery. External channels remain unconfigured."""

import frappe
from frappe.utils import add_to_date, now_datetime, today

from daymark.core.commands import enqueue, stable_id
from daymark.core.context import Access, active_roles
from daymark.core.documents import insert_owned, save_owned


def authorized_recipient(campus, user, student=None):
    roles = active_roles(user, campus)
    if not frappe.db.get_value("User", user, "enabled"):
        return False
    if not roles:
        return False
    if not student:
        return True
    if roles & {"Owner", "Principal", "Coordinator"}:
        return True
    if "Guardian" in roles and frappe.db.exists(
        "Daymark Guardian Link",
        {"campus": campus, "guardian_user": user, "student": student, "verified": 1},
    ):
        return True
    return bool(
        "Student" in roles
        and frappe.db.exists(
            "Daymark Student User",
            {"campus": campus, "student": student, "user": user, "active": 1},
        )
    )


def deliver(name):
    # Locking read sees the committed state and prevents two workers delivering one event.
    records = frappe.db.sql(
        "SELECT * FROM `tabDaymark Outbox` WHERE name=%s FOR UPDATE SKIP LOCKED", name, as_dict=True
    )
    if not records:
        return False
    row = frappe.get_doc({"doctype": "Daymark Outbox", **records[0]})
    if row.state == "Delivered" or (row.next_attempt and row.next_attempt > now_datetime()):
        return False
    savepoint = "delivery_" + stable_id(name)[:12]
    frappe.db.savepoint(savepoint)
    try:
        payload = frappe.parse_json(row.payload)
        delivered, suppressed = 0, 0
        for user in set(payload.get("recipients", [])):
            if not authorized_recipient(row.campus, user, payload.get("student")):
                suppressed += 1
                continue
            required = set(payload.get("required_roles", []))
            if required and not (active_roles(user, row.campus) & required):
                suppressed += 1
                continue
            preference = frappe.db.get_value(
                "Daymark Notification Preference",
                {"campus": row.campus, "user": user},
                "muted_topics",
            )
            if row.topic in frappe.parse_json(preference or "[]"):
                suppressed += 1
                continue
            key = stable_id(frappe.local.site, row.campus, row.event_key, user)
            if not frappe.db.exists("Daymark Notification", key):
                insert_owned(
                    "Daymark Notification",
                    {
                        "campus": row.campus,
                        "recipient": user,
                        "event_key": key,
                        "student": payload.get("student"),
                        "title": payload["title"],
                        "body": payload.get("body", ""),
                        "route": payload.get("route", "/"),
                        "read": 0,
                        "topic": row.topic,
                        "required_roles": frappe.as_json(sorted(required)),
                    },
                    name=key,
                )
            delivered += 1
        row.delivered_count, row.suppressed_count = delivered, suppressed
        row.state = "Delivered"
        row.last_error = None
        row.next_attempt = None
    except Exception as error:
        frappe.db.rollback(save_point=savepoint)
        row.state = "Failed"
        row.attempts += 1
        row.next_attempt = add_to_date(
            now_datetime(), seconds=min(3600, 2 ** min(row.attempts, 12))
        )
        row.last_error = (
            f"Delivery failed ({type(error).__name__}). An authorized operator can retry."
        )
    save_owned(row)
    return row.state == "Delivered"


def drain():
    names = frappe.get_all(
        "Daymark Outbox",
        filters={"state": ["in", ["Pending", "Failed"]]},
        pluck="name",
        limit=100,
        order_by="creation asc",
    )
    for name in names:
        try:
            deliver(name)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            frappe.log_error(
                title="Daymark outbox worker failure",
                message="Failed to process a queued local notification. Inspect its state with operator access.",
            )


def due_followups():
    for task in frappe.get_all(
        "Daymark Followup",
        filters={"state": "Open", "due_date": ["<=", today()]},
        fields=["name", "campus", "assigned_to", "title", "due_date"],
        limit=500,
    ):
        if not authorized_recipient(task.campus, task.assigned_to):
            continue
        access = Access(task.assigned_to, task.campus, frozenset())
        enqueue(
            access,
            "followup.due",
            f"followup-due:{task.name}:{today()}",
            {
                "recipients": [task.assigned_to],
                "title": task.title,
                "body": f"Follow-up due {task.due_date}. Review the outstanding document.",
                "route": "/students/admissions",
            },
        )
