import frappe

from daymark.core.commands import audit, enqueue, execute, stable_id
from daymark.core.context import EMPLOYMENT_ROLES, active_roles, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.jobs.outbox import authorized_recipient
from daymark.notifications.approvals import pending


def readable(campus, user, row):
    required = frappe.parse_json(row.get("required_roles") or "[]")
    return authorized_recipient(campus, user, row.student) and (
        not required or bool(active_roles(user, campus) & set(required))
    )


def notices(campus):
    access = authorize(campus)
    rows = frappe.get_all(
        "Daymark Notification",
        filters={"campus": campus, "recipient": access.user},
        fields=["name", "title", "body", "route", "read", "creation", "student", "required_roles"],
        order_by="creation desc",
        limit=100,
    )
    return [row for row in rows if readable(campus, access.user, row)]


def workspace(campus):
    access = authorize(campus)
    preference = frappe.db.get_value(
        "Daymark Notification Preference", {"campus": campus, "user": access.user}, "muted_topics"
    )
    reassignable, managers = [], []
    if access.roles & {"Owner", "Principal", "HR"}:
        reassignable = frappe.get_all(
            "Daymark Leave Request",
            filters={"campus": campus, "state": "Pending", "requested_by": ["!=", access.user]},
            fields=["name", "employee", "manager", "revision"],
            limit=100,
        )
        managers = sorted(
            set(
                frappe.get_all(
                    "Daymark Campus Membership",
                    filters={
                        "campus": campus,
                        "active": 1,
                        "school_role": ["in", list(EMPLOYMENT_ROLES | {"Owner"})],
                    },
                    pluck="user",
                )
            )
        )
    return {
        "notices": notices(campus),
        "approvals": pending(access),
        "reassignable": reassignable,
        "managers": managers,
        "muted_topics": frappe.parse_json(preference or "[]"),
        "external_channels": {
            "email": "Not configured",
            "sms": "Not configured",
            "whatsapp": "Not configured",
        },
    }


def mark_read(data):
    access = authorize(data.campus)

    def action():
        require(
            frappe.db.exists(
                "Daymark Notification",
                {"name": data.notification, "campus": access.campus, "recipient": access.user},
            ),
            "This notification is unavailable.",
            "NOT_FOUND",
            404,
        )
        doc = frappe.get_doc("Daymark Notification", data.notification)
        require(
            readable(access.campus, access.user, doc),
            "This notification is no longer available.",
            "FORBIDDEN",
            403,
        )
        frappe.db.set_value(doc.doctype, doc.name, "read", 1, update_modified=False)
        return {"notification": doc.name, "read": True}

    return execute(
        access, "notification.read", data.idempotency_key, data.model_dump(mode="json"), action
    )


def preferences(data):
    access = authorize(data.campus)

    def action():
        name = stable_id(access.campus, access.user, "notification-preference")
        if frappe.db.exists("Daymark Notification Preference", name):
            doc = frappe.get_doc("Daymark Notification Preference", name)
            doc.muted_topics = frappe.as_json(sorted(set(data.muted_topics)))
            save_owned(doc)
        else:
            doc = insert_owned(
                "Daymark Notification Preference",
                {
                    "campus": access.campus,
                    "user": access.user,
                    "muted_topics": frappe.as_json(sorted(set(data.muted_topics))),
                },
                name=name,
            )
        audit(
            access,
            "notifications.preferences",
            doc.doctype,
            doc.name,
            {"muted_topics": data.muted_topics},
        )
        return {"muted_topics": data.muted_topics}

    return execute(
        access,
        "notifications.preferences",
        data.idempotency_key,
        data.model_dump(mode="json"),
        action,
    )


def reassign_leave(data):
    access = authorize(data.campus, "people")
    require_roles(access, "Owner", "Principal", "HR")

    def action():
        require(
            frappe.db.exists(
                "Daymark Leave Request", {"name": data.request, "campus": access.campus}
            ),
            "This leave request is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Leave Request` WHERE name=%s FOR UPDATE", data.request
        )
        doc = frappe.get_doc("Daymark Leave Request", data.request)
        employee_user = frappe.db.get_value(
            "Daymark Employee Profile", {"employee": doc.employee, "campus": access.campus}, "user"
        )
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "Only unchanged pending leave can be reassigned.",
            "CONFLICT",
            409,
        )
        require(
            access.user not in {employee_user, doc.requested_by}
            and data.manager not in {employee_user, doc.requested_by},
            "Leave must retain independent review.",
            "FORBIDDEN",
            403,
        )
        require(
            frappe.db.get_value("User", data.manager, "enabled")
            and bool(active_roles(data.manager, access.campus) & (EMPLOYMENT_ROLES | {"Owner"})),
            "Choose an active staff manager from this campus.",
            "FORBIDDEN",
            403,
        )
        previous = doc.manager
        doc.manager = data.manager
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "leave.reassigned",
            doc.doctype,
            doc.name,
            {"before": previous, "after": data.manager, "reason": data.reason},
        )
        enqueue(
            access,
            "leave.reassigned",
            f"leave-reassigned:{doc.name}:{doc.revision}",
            {
                "recipients": [data.manager],
                "title": "Leave approval assigned to you",
                "route": "/leave",
            },
        )
        return {"request": doc.name, "revision": doc.revision, "manager": doc.manager}

    return execute(
        access, "leave.reassign", data.idempotency_key, data.model_dump(mode="json"), action
    )
