import frappe
from frappe.utils import today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.integrations.erpnext import commerce
from daymark.inventory.policies import balance, catalog, lock_items, settings
from daymark.study_packs.services import expand

SELLERS = ("Owner", "Principal", "Accountant", "Cashier")


def sale_doc(access, name, *, lock=False):
    require(
        frappe.db.exists("Daymark Sale", {"name": name, "campus": access.campus}),
        "This sale is unavailable.",
        "NOT_FOUND",
        404,
    )
    if lock:
        frappe.db.sql("SELECT name FROM `tabDaymark Sale` WHERE name=%s FOR UPDATE", name)
    return frappe.get_doc("Daymark Sale", name)


def invoice_sale(access, sale, config):
    require(not sale.invoice, "This delivery has already been invoiced.", "CONFLICT", 409)
    student = scoped_student(access, sale.student, create_account=True)
    delivery = frappe.get_doc("Delivery Note", sale.delivery_note)
    require(delivery.docstatus == 1, "This delivery is not posted.")
    doc = commerce.post(
        access,
        config,
        "sales",
        {
            "doctype": "Sales Invoice",
            **commerce.terms("Customer", student.customer, config),
            "due_date": today(),
            "debit_to": config.receivable_account,
            "custom_daymark_student": student.name,
            "update_stock": 0,
            "remarks": sale.reason,
            "items": [
                {
                    **commerce.line(config, r.warehouse, r.item_code, r.qty, r.rate),
                    "delivery_note": delivery.name,
                    "dn_detail": r.name,
                }
                for r in delivery.items
            ],
        },
        customer=student.customer,
    )
    sale.invoice = doc.name
    save_owned(sale)
    audit(access, "sale.invoiced", doc.doctype, doc.name, {"sale": sale.name})
    return doc


def create(data):
    access = authorize(data.campus, "sales")
    if data.invoice_now:
        require_roles(access, *SELLERS)

    def action():
        config, stock = settings_for(access.campus), settings(access.campus)
        scoped_student(access, data.student)
        frappe.db.sql("SELECT name FROM `tabStudent` WHERE name=%s FOR UPDATE", data.student)
        student = scoped_student(access, data.student, create_account=True)
        rows = expand(config.company, data.pack, data.pack_quantity) if data.pack else []
        for row in data.lines:
            item = catalog(config.company, row.item)
            rows.append(
                {
                    "item": row.item,
                    "quantity": row.quantity,
                    "unit_selling_price": str(money(item.selling_price)),
                    "price_revision": item.revision,
                }
            )
        require(rows, "Choose at least one item or study pack.")
        require(
            len({r["item"] for r in rows}) == len(rows),
            "An item cannot appear twice in the same delivery; combine quantities or use a separate sale.",
        )
        lock_items(r["item"] for r in rows)
        for row in rows:
            item = catalog(config.company, row["item"])
            row["title"] = item.title
            require(
                balance(row["item"], stock.warehouse).actual_qty >= row["quantity"],
                f"Insufficient stock for {item.title}.",
                "CONFLICT",
                409,
            )
        delivery = commerce.post(
            access,
            config,
            "sales",
            {
                "doctype": "Delivery Note",
                **commerce.terms("Customer", student.customer, config),
                "remarks": data.reason,
                "items": [
                    commerce.line(
                        config, stock.warehouse, r["item"], r["quantity"], r["unit_selling_price"]
                    )
                    for r in rows
                ],
            },
            customer=student.customer,
        )
        sale = insert_owned(
            "Daymark Sale",
            {
                "campus": access.campus,
                "company": config.company,
                "student": student.name,
                "rows": frappe.as_json(rows),
                "delivery_note": delivery.name,
                "reason": data.reason,
                "sold_by": access.user,
            },
        )
        invoice = invoice_sale(access, sale, config) if data.invoice_now else None
        audit(
            access,
            "sale.delivered",
            sale.doctype,
            sale.name,
            {"delivery": delivery.name, "invoice": invoice.name if invoice else None},
        )
        return {
            "sale": sale.name,
            "delivery": delivery.name,
            "invoice": invoice.name if invoice else None,
            "amount": str(money(delivery.grand_total)),
        }

    return execute(
        access, "sale.create", data.idempotency_key, data.model_dump(mode="json"), action
    )


def invoice(data):
    access = authorize(data.campus, "sales")
    require_roles(access, *SELLERS)

    def action():
        sale = sale_doc(access, data.sale, lock=True)
        doc = invoice_sale(access, sale, settings_for(access.campus))
        return {"invoice": doc.name, "amount": str(money(doc.grand_total))}

    return execute(
        access, "sale.invoice", data.idempotency_key, data.model_dump(mode="json"), action
    )
