import frappe

from daymark.core.errors import require


def company_price_authority(access, company):
    from daymark.core.context import authorize, require_roles

    # A shared company catalog affects every associated campus.
    for campus in frappe.get_all(
        "Daymark Campus", filters={"company": company, "active": 1}, pluck="name"
    ):
        scoped = authorize(campus, "inventory")
        require_roles(scoped, "Owner", "Principal", "Accountant")


def settings(campus):
    name = frappe.db.get_value("Daymark Inventory Settings", {"campus": campus}, "name")
    require(
        name, "Configure a campus warehouse and adjustment account first.", "NOT_CONFIGURED", 409
    )
    return frappe.get_doc("Daymark Inventory Settings", name)


def catalog(company, item):
    row = frappe.db.get_value(
        "Daymark Catalog Item",
        {"company": company, "item": item, "active": 1},
        ["name", "item", "title", "selling_price", "revision"],
        as_dict=True,
    )
    require(
        row
        and frappe.db.exists(
            "Item",
            {
                "name": item,
                "disabled": 0,
                "is_stock_item": 1,
                "stock_uom": "Nos",
                "has_serial_no": 0,
                "has_batch_no": 0,
            },
        ),
        "Choose an active stock item from this company’s catalog.",
    )
    return row


def lock_items(items):
    for name in sorted(set(items)):
        frappe.db.sql("SELECT name FROM `tabItem` WHERE name=%s FOR UPDATE", name)


def balance(item, warehouse):
    row = frappe.db.get_value(
        "Bin",
        {"item_code": item, "warehouse": warehouse},
        ["actual_qty", "stock_value", "valuation_rate"],
        as_dict=True,
    )
    return row or frappe._dict(actual_qty=0, stock_value=0, valuation_rate=0)
