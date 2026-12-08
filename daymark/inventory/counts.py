from decimal import Decimal

import frappe
from frappe.utils import today

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.integrations.erpnext import stock
from daymark.inventory.policies import balance, catalog, lock_items, settings


def snapshot(config, items):
    rows = []
    for item in sorted(items):
        catalog(config.company, item)
        state = balance(item, config.warehouse)
        last = frappe.get_all(
            "Stock Ledger Entry",
            filters={"item_code": item, "warehouse": config.warehouse},
            fields=["name"],
            order_by="creation desc",
            limit=1,
        )
        rows.append(
            {
                "item": item,
                "quantity": str(state.actual_qty),
                "value": str(state.stock_value),
                "valuation_rate": str(state.valuation_rate),
                "last_entry": last[0].name if last else None,
            }
        )
    return stable_id(frappe.as_json(rows)), {r["item"]: r for r in rows}


def submit(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Inventory", "Accountant")

    def action():
        config = settings(access.campus)
        day = today()
        period = day[:7]
        require(len({r.item for r in data.rows}) == len(data.rows), "Count each item once.")
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Inventory Settings` WHERE name=%s FOR UPDATE", config.name
        )
        existing = frappe.db.get_value(
            "Daymark Stock Count",
            {"campus": access.campus, "warehouse": config.warehouse, "period": period},
            "name",
        )
        previous = frappe.get_doc("Daymark Stock Count", existing) if existing else None
        require(
            (previous is None and data.expected_revision == 0)
            or (
                previous
                and previous.state == "Rejected"
                and previous.revision == data.expected_revision
            ),
            "This month already has a count. A rejected count needs its current revision before recounting.",
            "CONFLICT",
            409,
        )
        lock_items(r.item for r in data.rows)
        fingerprint, prior = snapshot(config, [r.item for r in data.rows])
        rows = []
        for row in data.rows:
            before = prior[row.item]
            require(
                row.counted_quantity == 0 or Decimal(before["valuation_rate"]) > 0,
                "Receive a valued opening quantity before counting an unvalued item.",
            )
            rows.append(
                {
                    **row.model_dump(),
                    "previous_quantity": before["quantity"],
                    "valuation_rate": before["valuation_rate"],
                }
            )
        values = {
            "campus": access.campus,
            "warehouse": config.warehouse,
            "count_date": day,
            "period": period,
            "rows": frappe.as_json(rows),
            "fingerprint": fingerprint,
            "reason": data.reason,
            "state": "Pending",
            "revision": previous.revision + 1 if previous else 1,
            "counted_by": access.user,
            "approved_by": None,
        }
        if previous:
            audit(
                access,
                "inventory.recount_started",
                previous.doctype,
                previous.name,
                {
                    "previous_rows": frappe.parse_json(previous.rows),
                    "previous_reason": previous.reason,
                },
            )
            previous.update(values)
            doc = save_owned(previous)
        else:
            doc = insert_owned("Daymark Stock Count", values)
        audit(access, "inventory.count_submitted", doc.doctype, doc.name, {"rows": rows})
        return {"count": doc.name, "revision": doc.revision, "state": "Pending"}

    return execute(
        access, "inventory.count", data.idempotency_key, data.model_dump(mode="json"), action
    )


def review(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        require(
            frappe.db.exists("Daymark Stock Count", {"name": data.count, "campus": access.campus}),
            "This stock count is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Stock Count` WHERE name=%s FOR UPDATE", data.count
        )
        doc = frappe.get_doc("Daymark Stock Count", data.count)
        require(
            doc.revision == data.expected_revision and doc.state == "Pending",
            "This count has already changed. Reload first.",
            "CONFLICT",
            409,
        )
        require(
            doc.counted_by != access.user,
            "Another authorized person must review the count.",
            "FORBIDDEN",
            403,
        )
        if data.action == "Approve":
            require(
                str(doc.count_date) == today(),
                "A physical count must be approved on its counting date. Reject and record a new count if it is stale.",
                "CONFLICT",
                409,
            )
            config = settings(access.campus)
            rows = frappe.parse_json(doc.rows)
            lock_items(r["item"] for r in rows)
            current, _ = snapshot(config, [r["item"] for r in rows])
            require(
                current == doc.fingerprint,
                "Stock moved after the count. Reject this count and recount before posting.",
                "CONFLICT",
                409,
            )
            changed = [r for r in rows if Decimal(r["previous_quantity"]) != r["counted_quantity"]]
            if changed:
                doc.reconciliation = stock.reconcile(access, config, changed).name
            doc.state = "Approved"
        else:
            doc.state = "Rejected"
        doc.approved_by = access.user
        doc.revision += 1
        save_owned(doc)
        audit(
            access,
            "inventory.count_" + doc.state.lower(),
            doc.doctype,
            doc.name,
            {"reason": data.reason, "reconciliation": doc.reconciliation},
        )
        return {"state": doc.state, "revision": doc.revision, "reconciliation": doc.reconciliation}

    return execute(
        access, "inventory.count_review", data.idempotency_key, data.model_dump(mode="json"), action
    )
