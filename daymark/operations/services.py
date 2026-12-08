import frappe
from frappe.utils import now_datetime

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import save_owned
from daymark.core.errors import require
from daymark.operations.health import readiness


def workspace(campus):
    access = authorize(campus)
    require_roles(access, "Owner", "Principal")
    notices = frappe.get_all(
        "Daymark Outbox",
        filters={"campus": campus, "state": ["in", ["Pending", "Failed"]]},
        fields=["name", "topic", "state", "attempts", "next_attempt", "last_error", "creation"],
        order_by="creation",
        limit=100,
    )
    imports = frappe.get_all(
        "Daymark Import Batch",
        filters={"campus": campus, "state": ["in", ["Queued", "Running", "Paused"]]},
        fields=["name", "source_system", "state", "total", "last_activity", "last_error"],
        order_by="creation",
        limit=100,
    )
    counts = dict(
        frappe.db.sql(
            "SELECT state,COUNT(*) FROM `tabDaymark Outbox` WHERE campus=%s GROUP BY state", campus
        )
    )
    reports = frappe.get_all(
        "Daymark Report Job",
        filters={
            "campus": campus,
            "requested_by": access.user,
            "state": ["in", ["Queued", "Running", "Failed"]],
        },
        fields=["name", "state", "creation", "started_at", "last_error"],
        order_by="creation",
        limit=100,
    )
    return {
        "health": readiness(campus),
        "outbox": notices,
        "imports": imports,
        "reports": reports,
        "notification_counts": counts,
        "generated_at": str(now_datetime()),
    }


def retry(data):
    access = authorize(data.campus)
    require_roles(access, "Owner", "Principal")

    def action():
        require(
            frappe.db.exists("Daymark Outbox", {"name": data.event, "campus": access.campus}),
            "Delivery event unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql("SELECT name FROM `tabDaymark Outbox` WHERE name=%s FOR UPDATE", data.event)
        doc = frappe.get_doc("Daymark Outbox", data.event)
        require(doc.state == "Failed", "Only a failed event can be retried.", "CONFLICT", 409)
        doc.state, doc.next_attempt, doc.last_error = "Pending", None, None
        save_owned(doc)
        audit(
            access, "notification.retry_requested", doc.doctype, doc.name, {"reason": data.reason}
        )
        return {"event": doc.name, "state": doc.state}

    return execute(
        access, "operations.retry", data.idempotency_key, data.model_dump(mode="json"), action
    )
