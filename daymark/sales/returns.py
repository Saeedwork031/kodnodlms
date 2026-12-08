import frappe
from frappe.utils import today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.core.money import money
from daymark.fees.configuration import scoped_student, settings_for
from daymark.integrations.erpnext import commerce
from daymark.inventory.policies import lock_items
from daymark.purchasing.policies import native_quantities, selected_rows
from daymark.sales.services import sale_doc


def return_goods(data):
    access = authorize(data.campus, "sales")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        sale = sale_doc(access, data.sale, lock=True)
        require(
            sale.invoice,
            "Invoice this delivery before issuing a component credit.",
            "CONFLICT",
            409,
        )
        config = settings_for(access.campus)
        student = scoped_student(access, sale.student)
        delivery, invoice = (
            frappe.get_doc("Delivery Note", sale.delivery_note),
            frappe.get_doc("Sales Invoice", sale.invoice),
        )
        require(
            delivery.docstatus == invoice.docstatus == 1,
            "The source delivery and invoice must be posted.",
        )
        selected = selected_rows(data.lines, delivery.items)
        returned = native_quantities(
            "Delivery Note", "Delivery Note Item", "dn_detail", [r.name for r in delivery.items]
        )
        # Only return notes have dn_detail pointing at the original Delivery Note Item.
        lock_items(r.item_code for r, _ in selected)
        rows = []
        for row, quantity in selected:
            require(
                quantity <= row.qty + returned.get(row.name, 0),
                "The return exceeds the original unreturned quantity.",
                "CONFLICT",
                409,
            )
            rows.append(
                {
                    **commerce.line(config, row.warehouse, row.item_code, -quantity, row.rate),
                    "dn_detail": row.name,
                }
            )
        returned_doc = commerce.post(
            access,
            config,
            "sales",
            {
                "doctype": "Delivery Note",
                **commerce.terms("Customer", student.customer, config),
                "is_return": 1,
                "return_against": delivery.name,
                "issue_credit_note": 0,
                "remarks": data.reason,
                "items": rows,
            },
            customer=student.customer,
        )
        invoice_rows = {r.item_code: r for r in invoice.items}
        credit = commerce.post(
            access,
            config,
            "sales",
            {
                "doctype": "Sales Invoice",
                **commerce.terms("Customer", student.customer, config),
                "is_return": 1,
                "return_against": invoice.name,
                "update_outstanding_for_self": 1,
                "update_stock": 0,
                "debit_to": config.receivable_account,
                "due_date": today(),
                "custom_daymark_student": student.name,
                "remarks": data.reason,
                "items": [
                    {
                        **commerce.line(config, r.warehouse, r.item_code, r.qty, r.rate),
                        "delivery_note": returned_doc.name,
                        "dn_detail": r.name,
                        "sales_invoice_item": invoice_rows[r.item_code].name,
                    }
                    for r in returned_doc.items
                ],
            },
            customer=student.customer,
            invoices=[invoice.name],
        )
        record = insert_owned(
            "Daymark Sale Return",
            {
                "campus": access.campus,
                "sale": sale.name,
                "delivery_return": returned_doc.name,
                "credit_note": credit.name,
                "reason": data.reason,
                "posted_by": access.user,
            },
        )
        audit(
            access,
            "sale.returned",
            record.doctype,
            record.name,
            {"amount": str(money(-credit.grand_total))},
        )
        return {
            "return": record.name,
            "credit_note": credit.name,
            "delivery_return": returned_doc.name,
            "amount": str(money(-credit.grand_total)),
        }

    return execute(
        access, "sale.return", data.idempotency_key, data.model_dump(mode="json"), action
    )


def allocate(data):
    access = authorize(data.campus, "fees")
    require_roles(access, "Owner", "Principal", "Accountant")

    def action():
        config = settings_for(access.campus)
        student = scoped_student(access, data.student)
        for name in sorted({data.credit_note, data.invoice}):
            require(
                frappe.db.exists(
                    "Sales Invoice",
                    {
                        "name": name,
                        "custom_daymark_campus": access.campus,
                        "custom_daymark_student": student.name,
                        "customer": student.customer,
                        "company": config.company,
                        "docstatus": 1,
                    },
                ),
                "This student's invoice or credit is unavailable.",
                "NOT_FOUND",
                404,
            )
            frappe.db.sql("SELECT name FROM `tabSales Invoice` WHERE name=%s FOR UPDATE", name)
        credit, invoice = (
            frappe.get_doc("Sales Invoice", data.credit_note),
            frappe.get_doc("Sales Invoice", data.invoice),
        )
        require(
            credit.is_return
            and credit.update_outstanding_for_self
            and not invoice.is_return
            and credit.currency == invoice.currency == "PKR",
            "Choose an available credit note and an unpaid invoice for this student.",
        )
        require(
            data.amount <= -money(credit.outstanding_amount)
            and data.amount <= money(invoice.outstanding_amount),
            "This amount exceeds the available credit or invoice balance. Reload before allocating.",
            "CONFLICT",
            409,
        )
        common = {
            "account": config.receivable_account,
            "party_type": "Customer",
            "party": student.customer,
            "cost_center": config.cost_center,
            "account_currency": "PKR",
            "exchange_rate": 1,
            "reference_type": "Sales Invoice",
        }
        # Same supported Credit Note journal structure used by ERPNext Payment Reconciliation.
        # Only receivables move between references; no cash, revenue or stock entry is invented.
        doc = commerce.post(
            access,
            config,
            "fees",
            {
                "doctype": "Journal Entry",
                "voucher_type": "Credit Note",
                "user_remark": data.reason,
                "accounts": [
                    {
                        **common,
                        "reference_name": credit.name,
                        "debit_in_account_currency": float(data.amount),
                    },
                    {
                        **common,
                        "reference_name": invoice.name,
                        "credit_in_account_currency": float(data.amount),
                    },
                ],
            },
            customer=student.customer,
            invoices=[credit.name, invoice.name],
        )
        insert_owned(
            "Daymark Credit Allocation",
            {
                "campus": access.campus,
                "student": student.name,
                "credit_note": credit.name,
                "invoice": invoice.name,
                "journal_entry": doc.name,
                "amount": str(data.amount),
                "reason": data.reason,
                "posted_by": access.user,
            },
        )
        audit(
            access,
            "credit.allocated",
            doc.doctype,
            doc.name,
            {"invoice": invoice.name, "credit_note": credit.name, "amount": str(data.amount)},
        )
        return {
            "journal_entry": doc.name,
            "outstanding": str(
                money(frappe.db.get_value("Sales Invoice", invoice.name, "outstanding_amount"))
            ),
            "remaining_credit": str(
                -money(frappe.db.get_value("Sales Invoice", credit.name, "outstanding_amount"))
            ),
        }

    return execute(
        access, "credit.allocate", data.idempotency_key, data.model_dump(mode="json"), action
    )
