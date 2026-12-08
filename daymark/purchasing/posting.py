import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import settings_for
from daymark.integrations.erpnext import commerce
from daymark.inventory.policies import balance, lock_items, settings
from daymark.purchasing.policies import native_quantities, receipt_doc, request_doc, selected_rows


def record(access, request, kind, doc, reason):
    insert_owned(
        "Daymark Purchase Event",
        {
            "campus": access.campus,
            "request": request.name,
            "kind": kind,
            "document_type": doc.doctype,
            "document_name": doc.name,
            "reason": reason,
            "posted_by": access.user,
        },
    )
    audit(
        access,
        "purchase." + kind.lower(),
        doc.doctype,
        doc.name,
        {"request": request.name, "reason": reason},
    )
    return {
        "document": doc.name,
        "document_type": doc.doctype,
        "amount": str(money(doc.get("grand_total") or doc.get("paid_amount") or 0)),
    }


def receive(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Inventory", "Procurement")

    def action():
        request = request_doc(access, data.request, lock=True)
        require(request.state == "Approved", "Approve the request before receiving supplies.")
        config, stock = settings_for(access.campus), settings(access.campus)
        order = frappe.get_doc("Purchase Order", request.purchase_order)
        require(
            order.docstatus == 1 and order.status not in {"Closed", "Cancelled"},
            "This purchase order is no longer open.",
        )
        selected = selected_rows(data.lines, order.items)
        received = native_quantities(
            "Purchase Receipt",
            "Purchase Receipt Item",
            "purchase_order_item",
            [r.name for r in order.items],
        )
        lock_items(r.item_code for r, _ in selected)
        rows = []
        for row, quantity in selected:
            require(
                quantity <= row.qty - received.get(row.name, 0),
                "Receipt exceeds the remaining ordered quantity.",
                "CONFLICT",
                409,
            )
            rows.append(
                {
                    **commerce.line(config, stock.warehouse, row.item_code, quantity, row.rate),
                    "received_qty": quantity,
                    "purchase_order": order.name,
                    "purchase_order_item": row.name,
                }
            )
        doc = commerce.post(
            access,
            config,
            "purchasing",
            {
                "doctype": "Purchase Receipt",
                **commerce.terms("Supplier", request.supplier, config),
                "remarks": data.reason,
                "items": rows,
            },
        )
        return record(access, request, "Receipt", doc, data.reason)

    return execute(
        access, "purchase.receive", data.idempotency_key, data.model_dump(mode="json"), action
    )


def return_goods(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Inventory", "Procurement")

    def action():
        request = request_doc(access, data.request, lock=True)
        receipt = receipt_doc(access, request, data.receipt)
        config, stock = settings_for(access.campus), settings(access.campus)
        selected = selected_rows(data.lines, receipt.items)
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
        lock_items(r.item_code for r, _ in selected)
        rows = []
        for row, quantity in selected:
            require(
                quantity <= row.qty + returned.get(row.name, 0) - billed.get(row.name, 0),
                "Only received, unreturned and unbilled quantities can be returned here.",
                "CONFLICT",
                409,
            )
            require(
                balance(row.item_code, stock.warehouse).actual_qty >= quantity,
                "There is insufficient stock for this supplier return.",
            )
            rows.append(
                {
                    **commerce.line(config, stock.warehouse, row.item_code, -quantity, row.rate),
                    "received_qty": -quantity,
                    "purchase_order": row.purchase_order,
                    "purchase_order_item": row.purchase_order_item,
                    "purchase_receipt_item": row.name,
                }
            )
        doc = commerce.post(
            access,
            config,
            "purchasing",
            {
                "doctype": "Purchase Receipt",
                **commerce.terms("Supplier", request.supplier, config),
                "is_return": 1,
                "return_against": receipt.name,
                "remarks": data.reason,
                "items": rows,
            },
        )
        return record(access, request, "Return", doc, data.reason)

    return execute(
        access, "purchase.return", data.idempotency_key, data.model_dump(mode="json"), action
    )


def bill(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        request = request_doc(access, data.request, lock=True)
        receipt = receipt_doc(access, request, data.receipt)
        config, stock = settings_for(access.campus), settings(access.campus)
        require(
            data.bill_date <= getdate(today()) <= data.due_date,
            "The supplier bill cannot be future-dated and its due date cannot precede posting.",
        )
        number = data.bill_number.strip().upper()
        frappe.db.sql("SELECT name FROM `tabSupplier` WHERE name=%s FOR UPDATE", request.supplier)
        require(
            not frappe.db.exists(
                "Daymark Supplier Bill",
                {"company": config.company, "supplier": request.supplier, "bill_number": number},
            ),
            "This supplier invoice number has already been recorded.",
            "CONFLICT",
            409,
        )
        selected = selected_rows(data.lines, receipt.items)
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
        rows = []
        for row, quantity in selected:
            require(
                quantity <= row.qty + returned.get(row.name, 0) - billed.get(row.name, 0),
                "Billing exceeds the net received, unbilled quantity.",
                "CONFLICT",
                409,
            )
            rows.append(
                {
                    **commerce.line(config, stock.warehouse, row.item_code, quantity, row.rate),
                    "purchase_order": row.purchase_order,
                    "po_detail": row.purchase_order_item,
                    "purchase_receipt": receipt.name,
                    "pr_detail": row.name,
                }
            )
        doc = commerce.post(
            access,
            config,
            "purchasing",
            {
                "doctype": "Purchase Invoice",
                **commerce.terms("Supplier", request.supplier, config),
                "update_stock": 0,
                "bill_no": number,
                "bill_date": data.bill_date,
                "due_date": data.due_date,
                "credit_to": frappe.db.get_value(
                    "Company", config.company, "default_payable_account"
                ),
                "remarks": data.reason,
                "items": rows,
            },
        )
        insert_owned(
            "Daymark Supplier Bill",
            {
                "campus": access.campus,
                "company": config.company,
                "supplier": request.supplier,
                "bill_number": number,
                "invoice": doc.name,
            },
        )
        return record(access, request, "Invoice", doc, data.reason)

    return execute(
        access, "purchase.bill", data.idempotency_key, data.model_dump(mode="json"), action
    )


def pay(data):
    access = authorize(data.campus, "purchasing")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        request = request_doc(access, data.request, lock=True)
        require(
            frappe.db.exists(
                "Daymark Purchase Event",
                {"request": request.name, "kind": "Invoice", "document_name": data.invoice},
            ),
            "This supplier invoice is unavailable.",
            "NOT_FOUND",
            404,
        )
        frappe.db.sql(
            "SELECT name FROM `tabPurchase Invoice` WHERE name=%s FOR UPDATE", data.invoice
        )
        invoice = frappe.get_doc("Purchase Invoice", data.invoice)
        require(
            invoice.docstatus == 1 and 0 < data.amount <= money(invoice.outstanding_amount),
            "Payment exceeds the outstanding supplier balance.",
            "CONFLICT",
            409,
        )
        config = settings_for(access.campus)
        account = config.cash_account if data.method == "Cash" else config.bank_account
        require(account, "Configure the school's bank account first.", "NOT_CONFIGURED", 409)
        require(
            not frappe.db.exists(
                "Payment Entry",
                {
                    "company": config.company,
                    "payment_type": "Pay",
                    "party": request.supplier,
                    "reference_no": data.reference,
                    "docstatus": 1,
                },
            ),
            "This supplier payment reference was already posted.",
            "CONFLICT",
            409,
        )
        doc = commerce.post(
            access,
            config,
            "purchasing",
            {
                "doctype": "Payment Entry",
                "payment_type": "Pay",
                "party_type": "Supplier",
                "party": request.supplier,
                "paid_from": account,
                "paid_to": invoice.credit_to,
                "paid_from_account_currency": "PKR",
                "paid_to_account_currency": "PKR",
                "paid_amount": float(data.amount),
                "received_amount": float(data.amount),
                "source_exchange_rate": 1,
                "target_exchange_rate": 1,
                "reference_no": data.reference,
                "reference_date": today(),
                "cost_center": config.cost_center,
                "references": [
                    {
                        "reference_doctype": "Purchase Invoice",
                        "reference_name": invoice.name,
                        "total_amount": invoice.grand_total,
                        "outstanding_amount": invoice.outstanding_amount,
                        "allocated_amount": float(data.amount),
                    }
                ],
            },
        )
        return record(access, request, "Payment", doc, data.reference)

    return execute(
        access, "purchase.pay", data.idempotency_key, data.model_dump(mode="json"), action
    )
