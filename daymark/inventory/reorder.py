"""Campus reorder advice; stock and purchasing still use native document workflows."""

import frappe

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.inventory.policies import catalog, settings


def approve(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal")

    def action():
        config = settings(access.campus)
        catalog(config.company, data.item)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        previous = frappe.get_all(
            "Daymark Reorder Policy",
            filters={"campus": access.campus, "item": data.item},
            fields=["version"],
            order_by="version desc",
            limit=1,
        )
        version = previous[0].version if previous else 0
        require(
            version == data.expected_version,
            "The reorder policy changed. Reload before approving.",
            "CONFLICT",
            409,
        )
        doc = insert_owned(
            "Daymark Reorder Policy",
            {
                "campus": access.campus,
                "item": data.item,
                "version": version + 1,
                "reorder_at": data.reorder_at,
                "target_quantity": data.target_quantity,
                "approved_by": access.user,
                "reason": data.reason,
            },
        )
        audit(access, "inventory.reorder_approved", doc.doctype, doc.name, {"version": doc.version})
        return {"policy": doc.name, "version": doc.version}

    return execute(
        access, "inventory.reorder", data.idempotency_key, data.model_dump(mode="json"), action
    )


def current(campus, items):
    result = {}
    for row in frappe.get_all(
        "Daymark Reorder Policy",
        filters={"campus": campus, "item": ["in", items or [""]]},
        fields=[
            "name",
            "item",
            "version",
            "reorder_at",
            "target_quantity",
            "approved_by",
            "reason",
            "creation",
        ],
        order_by="version desc",
    ):
        result.setdefault(row.item, row)
    return result
