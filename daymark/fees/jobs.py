"""Durable billing work; native documents and Completed state commit together."""

from uuid import uuid4

import frappe
from frappe.utils import add_to_date, now_datetime

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import DomainError, require
from daymark.fees.billing import POSTERS, billing_preview, post_billing
from daymark.fees.schemas import BillingCommand


def create(data):
    access = authorize(data.campus, "fees")
    require_roles(access, *POSTERS)

    def action():
        preview = billing_preview(data.campus, data.period)
        require(
            preview["fingerprint"] == data.preview_fingerprint,
            "Review the changed billing preview again.",
            "CONFLICT",
            409,
        )
        require(
            preview["can_post"] and not preview["exceptions"],
            "Resolve exceptions and wait for the invoice date before posting.",
            "CONFLICT",
            409,
        )
        require(
            preview["rows"] or (preview["transport"] and preview["transport"]["rows"]),
            "No unbilled charges remain.",
        )
        doc = insert_owned(
            "Daymark Billing Job",
            {
                "campus": data.campus,
                "period": data.period,
                "command": frappe.as_json(data.model_dump(mode="json")),
                "state": "Queued",
                "requested_by": access.user,
            },
        )
        audit(access, "fee.billing_queued", doc.doctype, doc.name, {"period": data.period})
        frappe.enqueue(
            "daymark.fees.jobs.process",
            name=doc.name,
            queue="long",
            enqueue_after_commit=True,
            job_id="daymark-billing-" + doc.name,
            deduplicate=True,
        )
        return {"job": doc.name, "state": doc.state}

    return execute(access, "fee.queue", data.idempotency_key, data.model_dump(mode="json"), action)


def status(campus, name):
    access = authorize(campus, "fees")
    require_roles(access, *POSTERS)
    require(
        frappe.db.exists("Daymark Billing Job", {"campus": campus, "name": name}),
        "Billing job unavailable.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Billing Job", name)
    return {
        "name": doc.name,
        "period": doc.period,
        "state": doc.state,
        "requested_by": doc.requested_by,
        "result": frappe.parse_json(doc.result or "null"),
        "last_error": doc.last_error,
    }


def claim(name):
    if not frappe.db.sql(
        "SELECT name FROM `tabDaymark Billing Job` WHERE name=%s FOR UPDATE SKIP LOCKED", name
    ):
        return None
    doc = frappe.get_doc("Daymark Billing Job", name)
    if (
        doc.state == "Running"
        and doc.started_at
        and doc.started_at < add_to_date(now_datetime(), minutes=-10)
    ):
        doc.state = "Queued"
    if doc.state != "Queued":
        return None
    doc.state, doc.lease, doc.started_at = "Running", uuid4().hex, now_datetime()
    save_owned(doc)
    return doc.lease


def process(name):
    lease = claim(name)
    frappe.db.commit()
    if not lease:
        return False
    original = frappe.session.user
    try:
        frappe.db.sql("SELECT name FROM `tabDaymark Billing Job` WHERE name=%s FOR UPDATE", name)
        doc = frappe.get_doc("Daymark Billing Job", name)
        if doc.state != "Running" or doc.lease != lease:
            return False
        frappe.set_user(doc.requested_by)
        # Permissions, active module, current rule fingerprint and posting calendar
        # are rechecked inside the same transaction as all native postings.
        result = post_billing(BillingCommand.model_validate(frappe.parse_json(doc.command)))
        doc.result, doc.state, doc.completed_at = (
            frappe.as_json(result),
            "Completed",
            now_datetime(),
        )
        doc.last_error = None
        save_owned(doc)
        frappe.db.commit()
        return True
    except Exception as error:
        frappe.db.rollback()
        frappe.db.sql("SELECT name FROM `tabDaymark Billing Job` WHERE name=%s FOR UPDATE", name)
        doc = frappe.get_doc("Daymark Billing Job", name)
        if doc.state == "Running" and doc.lease == lease:
            doc.state, doc.completed_at = "Failed", now_datetime()
            doc.last_error = (
                error.message
                if isinstance(error, DomainError)
                else f"Billing failed ({type(error).__name__}). Review the preview and retry; no batch was committed."
            )
            save_owned(doc)
            frappe.db.commit()
        return False
    finally:
        frappe.set_user(original)


def drain():
    for name in frappe.get_all(
        "Daymark Billing Job",
        filters={"state": ["in", ["Queued", "Running"]]},
        pluck="name",
        order_by="creation asc",
        limit=3,
    ):
        process(name)
