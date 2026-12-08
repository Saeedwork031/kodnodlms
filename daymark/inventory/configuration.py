import frappe

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.fees.configuration import settings_for
from daymark.inventory.policies import company_price_authority


def configure(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal")

    def action():
        finance = settings_for(access.campus)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        require(
            not frappe.db.exists("Daymark Inventory Settings", {"campus": access.campus}),
            "This campus already has a warehouse configured.",
            "CONFLICT",
            409,
        )
        require(
            frappe.db.exists(
                "Account",
                {
                    "name": data.adjustment_account,
                    "company": finance.company,
                    "is_group": 0,
                    "root_type": "Expense",
                    "disabled": 0,
                },
            ),
            "Choose a valid expense adjustment account for this company.",
        )
        company = frappe.get_doc("Company", finance.company)
        require(
            company.enable_perpetual_inventory and company.default_inventory_account,
            "Configure perpetual inventory and the company stock account first.",
            "NOT_CONFIGURED",
            409,
        )
        warehouse = frappe.get_doc(
            {
                "doctype": "Warehouse",
                "warehouse_name": data.warehouse_name + " · " + access.campus,
                "company": finance.company,
                "is_group": 0,
                "account": company.default_inventory_account,
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Inventory Settings",
            {
                "campus": access.campus,
                "company": finance.company,
                "warehouse": warehouse.name,
                "adjustment_account": data.adjustment_account,
                "approved_by": access.user,
            },
        )
        campus = frappe.get_doc("Daymark Campus", access.campus)
        campus.warehouse = warehouse.name
        save_owned(campus)
        audit(access, "inventory.configured", doc.doctype, doc.name)
        return {"warehouse": warehouse.name}

    return execute(
        access, "inventory.configure", data.idempotency_key, data.model_dump(mode="json"), action
    )


def create_item(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        finance = settings_for(access.campus)
        company_price_authority(access, finance.company)
        sku = data.sku.upper()
        frappe.db.sql("SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE", finance.company)
        code = "DM-STOCK-" + stable_id(finance.company, sku)[:20]
        require(
            not frappe.db.exists("Daymark Catalog Item", {"company": finance.company, "sku": sku}),
            "This item code already exists in the company catalog.",
            "CONFLICT",
            409,
        )
        item = frappe.get_doc(
            {
                "doctype": "Item",
                "item_code": code,
                "item_name": data.title,
                "description": data.title,
                "item_group": "All Item Groups",
                "stock_uom": "Nos",
                "is_stock_item": 1,
                "is_sales_item": 1,
                "is_purchase_item": 1,
                "allow_negative_stock": 0,
                "valuation_method": "Moving Average",
                "custom_daymark_campus": access.campus,
            }
        ).insert(ignore_permissions=True)
        doc = insert_owned(
            "Daymark Catalog Item",
            {
                "campus": access.campus,
                "company": finance.company,
                "sku": sku,
                "item": item.name,
                "title": data.title,
                "selling_price": str(data.selling_price),
                "revision": 1,
                "approved_by": access.user,
                "active": 1,
            },
        )
        audit(access, "catalog.item_created", doc.doctype, doc.name)
        return {"catalog_item": doc.name, "item": item.name, "revision": 1}

    return execute(
        access, "inventory.item", data.idempotency_key, data.model_dump(mode="json"), action
    )


def price(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        finance = settings_for(access.campus)
        company_price_authority(access, finance.company)
        require(
            frappe.db.exists(
                "Daymark Catalog Item", {"name": data.catalog_item, "company": finance.company}
            ),
            "This item is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Catalog Item` WHERE name=%s FOR UPDATE", data.catalog_item
        )
        doc = frappe.get_doc("Daymark Catalog Item", data.catalog_item)
        require(
            doc.revision == data.expected_revision,
            "Price changed. Reload before saving.",
            "CONFLICT",
            409,
        )
        before = doc.selling_price
        doc.selling_price = str(data.selling_price)
        doc.revision += 1
        doc.approved_by = access.user
        save_owned(doc)
        audit(
            access,
            "catalog.price_changed",
            doc.doctype,
            doc.name,
            {"before": str(before), "after": str(data.selling_price), "reason": data.reason},
        )
        return {"revision": doc.revision}

    return execute(
        access, "inventory.price", data.idempotency_key, data.model_dump(mode="json"), action
    )
