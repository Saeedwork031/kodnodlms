import frappe

from daymark.core.context import authorize
from daymark.fees.configuration import settings_for
from daymark.purchasing.policies import native_quantities, request_doc


def workspace(campus):
    access = authorize(campus, "purchasing")
    config = settings_for(campus)
    from daymark.purchasing.urgent import workspace as policy_workspace

    return {
        "urgent_policy": policy_workspace(campus),
        "requests": frappe.get_all(
            "Daymark Purchase Request",
            filters={"campus": campus},
            fields=[
                "name",
                "supplier",
                "state",
                "reason",
                "needed_on",
                "revision",
                "purchase_order",
                "requested_by",
                "urgent",
                "urgent_policy",
            ],
            order_by="urgent desc, creation desc",
            limit=100,
        ),
        "suppliers": frappe.get_all(
            "Supplier",
            filters={"custom_daymark_campus": campus, "disabled": 0},
            fields=["name", "supplier_name"],
            order_by="supplier_name",
            limit=500,
        ),
        "items": frappe.get_all(
            "Daymark Catalog Item",
            filters={"company": config.company, "active": 1},
            fields=["item", "title"],
            order_by="title",
            limit=500,
        ),
        "packs": frappe.get_all(
            "Daymark Study Pack",
            filters={"company": config.company},
            fields=["name", "title", "version", "components"],
            order_by="title, version desc",
            limit=500,
        ),
        "can_request": bool(access.roles & {"Owner", "Principal", "Procurement", "Inventory"}),
        "can_supplier": bool(access.roles & {"Owner", "Principal", "Procurement", "Accountant"}),
    }


def detail(campus, request):
    access = authorize(campus, "purchasing")
    doc = request_doc(access, request)
    order = frappe.get_doc("Purchase Order", doc.purchase_order) if doc.purchase_order else None
    events = frappe.get_all(
        "Daymark Purchase Event",
        filters={"campus": campus, "request": doc.name},
        fields=["kind", "document_type", "document_name", "reason", "creation"],
        order_by="creation",
        limit=500,
    )
    receipts, invoices, rows = [], [], []
    if order:
        received = native_quantities(
            "Purchase Receipt",
            "Purchase Receipt Item",
            "purchase_order_item",
            [r.name for r in order.items],
        )
        for r in order.items:
            rows.append(
                {
                    "source_line": r.name,
                    "item": r.item_code,
                    "title": r.item_name,
                    "ordered": r.qty,
                    "received": received.get(r.name, 0),
                    "remaining": r.qty - received.get(r.name, 0),
                    "unit_cost": r.rate,
                }
            )
    for event in events:
        if event.kind == "Receipt":
            receipt = frappe.get_doc("Purchase Receipt", event.document_name)
            if receipt.docstatus != 1:
                continue
            returned = native_quantities(
                "Purchase Receipt",
                "Purchase Receipt Item",
                "purchase_receipt_item",
                [r.name for r in receipt.items],
            )
            billed = native_quantities(
                "Purchase Invoice",
                "Purchase Invoice Item",
                "pr_detail",
                [r.name for r in receipt.items],
            )
            receipts.append(
                {
                    "name": receipt.name,
                    "rows": [
                        {
                            "source_line": r.name,
                            "title": r.item_name,
                            "received": r.qty,
                            "returned": -returned.get(r.name, 0),
                            "billed": billed.get(r.name, 0),
                            "available": r.qty + returned.get(r.name, 0) - billed.get(r.name, 0),
                            "unit_cost": r.rate,
                        }
                        for r in receipt.items
                    ],
                }
            )
        elif event.kind == "Invoice":
            invoices.append(
                frappe.db.get_value(
                    "Purchase Invoice",
                    event.document_name,
                    ["name", "bill_no", "grand_total", "outstanding_amount", "docstatus"],
                    as_dict=True,
                )
            )
    return {
        "name": doc.name,
        "supplier": doc.supplier,
        "state": doc.state,
        "reason": doc.reason,
        "revision": doc.revision,
        "order": doc.purchase_order,
        "requested_by": doc.requested_by,
        "urgent": bool(doc.urgent),
        "urgent_policy": doc.urgent_policy,
        "requested_rows": frappe.parse_json(doc.rows),
        "order_rows": rows,
        "receipts": receipts,
        "invoices": invoices,
        "events": events,
        "can_approve": bool(access.roles & {"Owner", "Principal"})
        and doc.requested_by != access.user,
        "can_receive": bool(access.roles & {"Owner", "Principal", "Inventory", "Procurement"}),
        "can_pay": bool(access.roles & {"Owner", "Principal", "Accountant"}),
    }
