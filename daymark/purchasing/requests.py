import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.fees.configuration import settings_for
from daymark.integrations.erpnext import commerce
from daymark.inventory.policies import catalog, settings
from daymark.purchasing.policies import request_doc
from daymark.study_packs.services import expand


def supplier(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Procurement", "Accountant")

    def action():
        settings_for(access.campus)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require(
            not frappe.db.exists(
                "Supplier", {"custom_daymark_campus": access.campus, "supplier_name": data.title}
            ),
            "This supplier already exists in the campus.",
            "CONFLICT",
            409,
        )
        doc = frappe.get_doc(
            {
                "doctype": "Supplier",
                "supplier_name": data.title,
                "supplier_type": "Company",
                "custom_daymark_campus": access.campus,
            }
        ).insert(
            ignore_permissions=True, set_name="DM-SUP-" + stable_id(access.campus, data.title)[:20]
        )
        audit(access, "supplier.created", doc.doctype, doc.name)
        return {"supplier": doc.name}

    return execute(
        access, "purchase.supplier", data.idempotency_key, data.model_dump(mode="json"), action
    )


def create(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Procurement", "Inventory")

    def action():
        config = settings_for(access.campus)
        settings(access.campus)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        urgent_policy = None
        if data.urgent:
            from daymark.purchasing.urgent import require_urgent

            urgent_policy = require_urgent(
                access.campus, sum(r.quantity * r.unit_cost for r in data.lines), data.reason
            )
        require(data.needed_on >= getdate(today()), "Choose today or a future required date.")
        require(
            frappe.db.exists(
                "Supplier",
                {"name": data.supplier, "custom_daymark_campus": access.campus, "disabled": 0},
            ),
            "Choose an active supplier from this campus.",
        )
        rows = []
        for row in data.lines:
            item = catalog(config.company, row.item)
            rows.append({**row.model_dump(mode="json"), "title": item.title})
        if data.pack:
            expanded = expand(config.company, data.pack, data.pack_quantity)
            require(
                {r["item"]: r["quantity"] for r in expanded}
                == {r.item: r.quantity for r in data.lines},
                "Requested components must match the selected pack version and number of sets.",
            )
        doc = insert_owned(
            "Daymark Purchase Request",
            {
                "campus": access.campus,
                "company": config.company,
                "supplier": data.supplier,
                "needed_on": data.needed_on,
                "reason": data.reason,
                "pack": data.pack,
                "pack_quantity": data.pack_quantity,
                "rows": frappe.as_json(rows),
                "state": "Pending",
                "revision": 1,
                "requested_by": access.user,
                "urgent": int(data.urgent),
                "urgent_policy": urgent_policy,
            },
        )
        audit(access, "purchase.requested", doc.doctype, doc.name)
        from daymark.notifications.events import role_event

        role_event(
            access,
            "purchase.requested",
            f"purchase-request:{doc.name}",
            {"Owner", "Principal"},
            "Urgent purchase approval requested" if data.urgent else "Purchase approval requested",
            "/purchasing/" + doc.name,
            [access.user],
        )
        return {"request": doc.name, "state": doc.state, "revision": doc.revision}

    return execute(
        access, "purchase.request", data.idempotency_key, data.model_dump(mode="json"), action
    )


def approve(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal")

    def action():
        doc = request_doc(access, data.request, lock=True)
        require(
            doc.state == "Pending" and doc.revision == data.expected_revision,
            "This request changed. Reload before reviewing.",
            "CONFLICT",
            409,
        )
        require(
            doc.requested_by != access.user,
            "Another authorized person must review the request.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            config, stock = settings_for(access.campus), settings(access.campus)
            require(
                getdate(doc.needed_on) >= getdate(today()),
                "The required date has passed. Submit an updated request.",
            )
            rows = frappe.parse_json(doc.rows)
            if doc.urgent:
                from daymark.core.money import money
                from daymark.purchasing.urgent import require_urgent

                require_urgent(
                    access.campus,
                    sum(r["quantity"] * money(r["unit_cost"]) for r in rows),
                    doc.reason,
                    doc.urgent_policy,
                )
            for r in rows:
                catalog(config.company, r["item"])
            order = commerce.post(
                access,
                config,
                "purchasing",
                {
                    "doctype": "Purchase Order",
                    **commerce.terms("Supplier", doc.supplier, config),
                    "transaction_date": today(),
                    "schedule_date": doc.needed_on,
                    "remarks": doc.reason,
                    "items": [
                        {
                            **commerce.line(
                                config, stock.warehouse, r["item"], r["quantity"], r["unit_cost"]
                            ),
                            "schedule_date": doc.needed_on,
                        }
                        for r in rows
                    ],
                },
            )
            doc.purchase_order = order.name
            doc.state = "Approved"
        else:
            doc.state = "Rejected"
        doc.approved_by, doc.revision = access.user, doc.revision + 1
        save_owned(doc)
        audit(
            access,
            "purchase." + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "order": doc.purchase_order},
        )
        return {
            "request": doc.name,
            "state": doc.state,
            "revision": doc.revision,
            "order": doc.purchase_order,
        }

    return execute(
        access, "purchase.review", data.idempotency_key, data.model_dump(mode="json"), action
    )
