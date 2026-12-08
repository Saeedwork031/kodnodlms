import frappe

from daymark.core.context import authorize
from daymark.fees.configuration import settings_for
from daymark.inventory.reorder import current


def workspace(campus, q="", page=1):
    from daymark.inventory.schemas import CatalogQuery

    query = CatalogQuery(q=q, page=page)
    access = authorize(campus, "inventory")
    finance = settings_for(campus)
    config = frappe.db.get_value(
        "Daymark Inventory Settings",
        {"campus": campus},
        ["warehouse", "adjustment_account"],
        as_dict=True,
    )
    items = frappe.get_all(
        "Daymark Catalog Item",
        filters={"company": finance.company, "active": 1},
        or_filters={"title": ["like", "%" + query.q + "%"], "sku": ["like", "%" + query.q + "%"]},
        fields=["name", "item", "sku", "title", "selling_price", "revision"],
        order_by="title, name",
        start=(query.page - 1) * 500,
        limit=501,
    )
    has_more = len(items) > 500
    items = items[:500]
    balances = (
        {
            r.item_code: r
            for r in frappe.get_all(
                "Bin",
                filters={
                    "warehouse": config.warehouse,
                    "item_code": ["in", [r.item for r in items] or [""]],
                },
                fields=["item_code", "actual_qty", "stock_value"],
            )
        }
        if config
        else {}
    )
    policies = current(campus, [row.item for row in items])
    for row in items:
        state = balances.get(row.item)
        rule = policies.get(row.item)
        quantity = state.actual_qty if state else 0
        row.update(
            quantity=quantity,
            stock_value=state.stock_value if state else 0,
            reorder=rule,
            reorder_needed=quantity <= rule.reorder_at if rule else None,
            suggested_quantity=max(0, rule.target_quantity - quantity)
            if rule and quantity <= rule.reorder_at
            else 0,
        )
    return {
        "company": finance.company,
        "warehouse": config.warehouse if config else None,
        "items": items,
        "catalog_page": query.page,
        "catalog_has_more": has_more,
        "count_available": query.page == 1 and not query.q and not has_more,
        "can_configure": bool(access.roles & {"Owner", "Principal"}),
        "can_price": bool(access.roles & {"Owner", "Principal", "Accountant"}),
        "can_move": bool(access.roles & {"Owner", "Principal", "Inventory", "Accountant"}),
        "accounts": frappe.get_all(
            "Account",
            filters={
                "company": finance.company,
                "is_group": 0,
                "root_type": "Expense",
                "disabled": 0,
            },
            fields=["name", "account_name"],
        )
        if access.roles & {"Owner", "Principal"}
        else [],
        "movements": frappe.get_all(
            "Daymark Stock Movement",
            or_filters={"campus": campus, "target_campus": campus},
            fields=["name", "kind", "stock_entry", "target_campus", "reason", "creation"],
            order_by="creation desc",
            limit=100,
        ),
        "counts": frappe.get_all(
            "Daymark Stock Count",
            filters={"campus": campus},
            fields=[
                "name",
                "period",
                "state",
                "revision",
                "counted_by",
                "reconciliation",
                "rows",
                "reason",
            ],
            order_by="creation desc",
            limit=24,
        ),
        "ledger": frappe.get_all(
            "Stock Ledger Entry",
            filters={"warehouse": config.warehouse, "is_cancelled": 0},
            fields=[
                "name",
                "item_code",
                "voucher_type",
                "voucher_no",
                "actual_qty",
                "qty_after_transaction",
                "stock_value_difference",
                "posting_date",
                "posting_time",
            ],
            order_by="creation desc",
            limit=100,
        )
        if config
        else [],
    }
