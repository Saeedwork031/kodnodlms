from decimal import Decimal

import frappe

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import settings_for
from daymark.inventory.policies import catalog, company_price_authority


def create(data):
    access = authorize(data.campus, "inventory")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        finance = settings_for(access.campus)
        company_price_authority(access, finance.company)
        frappe.db.sql("SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE", finance.company)
        code = data.pack_code.upper()
        versions = frappe.get_all(
            "Daymark Study Pack",
            filters={"company": finance.company, "pack_code": code},
            fields=["version"],
            order_by="version desc",
            limit=1,
        )
        latest = versions[0].version if versions else 0
        require(
            latest == data.expected_version,
            "Pack composition changed. Reload before approving a new version.",
            "CONFLICT",
            409,
        )
        components = []
        for row in data.components:
            item = catalog(finance.company, row.item)
            components.append({**row.model_dump(mode="json"), "title": item.title})
        total = sum((r.unit_selling_price * r.quantity for r in data.components), Decimal(0))
        doc = insert_owned(
            "Daymark Study Pack",
            {
                "campus": access.campus,
                "company": finance.company,
                "pack_code": code,
                "title": data.title,
                "version": latest + 1,
                "components": frappe.as_json(components),
                "selling_price": str(money(total)),
                "approved_by": access.user,
            },
        )
        audit(
            access,
            "pack.version_approved",
            doc.doctype,
            doc.name,
            {"version": doc.version, "total": str(money(total))},
        )
        return {"pack": doc.name, "version": doc.version, "selling_price": str(money(total))}

    return execute(
        access, "pack.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def expand(company, pack, quantity):
    require(
        frappe.db.exists("Daymark Study Pack", {"name": pack, "company": company}),
        "Choose a study pack from this company.",
        "NOT_FOUND",
        404,
    )
    doc = frappe.get_doc("Daymark Study Pack", pack)
    require(
        isinstance(quantity, int) and 1 <= quantity <= 1000,
        "Choose a whole pack quantity between 1 and 1,000.",
    )
    return [
        {
            "item": r["item"],
            "quantity": r["quantity"] * quantity,
            "unit_selling_price": r["unit_selling_price"],
            "pack": doc.name,
            "pack_version": doc.version,
        }
        for r in frappe.parse_json(doc.components)
    ]


def workspace(campus):
    authorize(campus, "inventory")
    company = settings_for(campus).company
    rows = frappe.get_all(
        "Daymark Study Pack",
        filters={"company": company},
        fields=["name", "pack_code", "title", "version", "selling_price", "components"],
        order_by="pack_code, version desc",
        limit=500,
    )
    for row in rows:
        row.components = frappe.parse_json(row.components)
    return rows
