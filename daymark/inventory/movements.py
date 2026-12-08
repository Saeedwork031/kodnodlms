from decimal import Decimal

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.integrations.erpnext import stock
from daymark.inventory.policies import balance, catalog, lock_items, settings


def move(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Inventory", "Accountant")
    # Direct receipts are controlled adjustments/opening stock. Procurement uses purchase receipts.
    if data.kind == "Material Receipt":
        require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        config = settings(access.campus)
        target = None
        if data.target_campus:
            authorize(data.target_campus, "inventory")
            require(data.target_campus != access.campus, "Choose another campus.")
            target = settings(data.target_campus)
            require(
                target.company == config.company,
                "Stock transfers require the same legal company. Use inter-company commerce otherwise.",
            )
        lock_items(r.item for r in data.lines)
        for row in data.lines:
            catalog(config.company, row.item)
            if data.kind != "Material Receipt":
                require(
                    Decimal(str(balance(row.item, config.warehouse).actual_qty)) >= row.quantity,
                    "There is not enough available stock for this movement.",
                    "CONFLICT",
                    409,
                )
        native = stock.move(
            access, config, data.kind, [r.model_dump() for r in data.lines], data.reason, target
        )
        doc = insert_owned(
            "Daymark Stock Movement",
            {
                "campus": access.campus,
                "target_campus": data.target_campus,
                "stock_entry": native.name,
                "kind": data.kind,
                "reason": data.reason,
                "posted_by": access.user,
            },
        )
        audit(
            access,
            "inventory.moved",
            doc.doctype,
            doc.name,
            {"native": native.name, "kind": data.kind, "target_campus": data.target_campus},
        )
        return {"movement": doc.name, "stock_entry": native.name}

    return execute(
        access, "inventory.move", data.idempotency_key, data.model_dump(mode="json"), action
    )
