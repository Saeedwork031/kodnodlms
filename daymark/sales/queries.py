import frappe

from daymark.core.context import authorize
from daymark.fees.configuration import settings_for
from daymark.inventory.policies import balance, settings
from daymark.purchasing.policies import native_quantities
from daymark.sales.services import SELLERS, sale_doc


def workspace(campus):
    access = authorize(campus, "sales")
    config, stock = settings_for(campus), settings(campus)
    items = frappe.get_all(
        "Daymark Catalog Item",
        filters={"company": config.company, "active": 1},
        fields=["item", "title", "selling_price"],
        order_by="title",
        limit=500,
    )
    for row in items:
        row.quantity = balance(row.item, stock.warehouse).actual_qty
    students = frappe.db.sql(
        """SELECT DISTINCT s.name, s.student_name FROM `tabStudent` s
        JOIN `tabDaymark Enrollment` e ON e.student=s.name WHERE e.campus=%s ORDER BY s.student_name LIMIT 1000""",
        campus,
        as_dict=True,
    )
    return {
        "items": items,
        "students": students,
        "packs": frappe.get_all(
            "Daymark Study Pack",
            filters={"company": config.company},
            fields=["name", "title", "version", "selling_price"],
            order_by="title, version desc",
            limit=500,
        ),
        "sales": frappe.get_all(
            "Daymark Sale",
            filters={"campus": campus},
            fields=["name", "student", "delivery_note", "invoice", "creation"],
            order_by="creation desc",
            limit=100,
        ),
        "can_invoice": bool(access.roles.intersection(SELLERS)),
    }


def detail(campus, sale):
    access = authorize(campus, "sales")
    doc = sale_doc(access, sale)
    delivery = frappe.get_doc("Delivery Note", doc.delivery_note)
    returned = native_quantities(
        "Delivery Note", "Delivery Note Item", "dn_detail", [r.name for r in delivery.items]
    )
    credits = frappe.get_all(
        "Daymark Sale Return",
        filters={"campus": campus, "sale": doc.name},
        fields=["name", "credit_note", "delivery_return", "reason"],
        order_by="creation desc",
        limit=100,
    )
    for credit in credits:
        native = frappe.get_doc("Sales Invoice", credit.credit_note)
        credit.update(amount=-native.grand_total, available=-native.outstanding_amount)
    return {
        "name": doc.name,
        "student": doc.student,
        "delivery": delivery.name,
        "invoice": doc.invoice,
        "amount": delivery.grand_total,
        "snapshot": frappe.parse_json(doc.rows),
        "rows": [
            {
                "source_line": r.name,
                "title": r.item_name,
                "quantity": r.qty,
                "returned": -returned.get(r.name, 0),
                "available": r.qty + returned.get(r.name, 0),
                "unit_price": r.rate,
            }
            for r in delivery.items
        ],
        "credits": credits,
        "invoices": frappe.get_all(
            "Sales Invoice",
            filters={
                "custom_daymark_campus": campus,
                "custom_daymark_student": doc.student,
                "docstatus": 1,
                "is_return": 0,
                "outstanding_amount": [">", 0],
            },
            fields=["name", "grand_total", "outstanding_amount", "posting_date"],
            limit=100,
        ),
        "can_invoice": bool(access.roles.intersection(SELLERS)),
        "can_return": bool(access.roles & {"Owner", "Principal", "Accountant"}),
    }
