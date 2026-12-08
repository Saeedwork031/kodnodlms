"""Use ERPNext's supported reconciliation and document operations only."""

import frappe
from erpnext.accounts.utils import reconcile_against_document

from daymark.integrations.erpnext.finance import account_read_scope


def allocate_advance(config, student, payment, target, amount):
    old = frappe.flags.get("ignore_party_validation")
    try:
        with account_read_scope(
            config.campus,
            config.company,
            [target.name] if target.doctype == "Sales Invoice" else [],
            student.customer,
            journals=[target.name] if target.doctype == "Journal Entry" else [],
        ):
            reconcile_against_document(
                [
                    frappe._dict(
                        {
                            "voucher_type": "Payment Entry",
                            "voucher_no": payment.name,
                            "voucher_detail_no": None,
                            "against_voucher_type": target.doctype,
                            "against_voucher": target.name,
                            "account": config.receivable_account,
                            "exchange_rate": 1,
                            "party_type": "Customer",
                            "party": student.customer,
                            "is_advance": "Yes",
                            "dr_or_cr": "credit_in_account_currency",
                            "unreconciled_amount": payment.unallocated_amount,
                            "unadjusted_amount": payment.unallocated_amount,
                            "allocated_amount": float(amount),
                            "difference_amount": 0,
                            "difference_account": None,
                            "cost_center": config.cost_center,
                        }
                    )
                ]
            )
    finally:
        frappe.flags.ignore_party_validation = old


def post(config, values, *, student=None, invoices=None):
    values.update(
        company=config.company, custom_daymark_campus=config.campus, cost_center=config.cost_center
    )
    with account_read_scope(
        config.campus, config.company, invoices, student.customer if student else None
    ):
        doc = frappe.get_doc(values)
        doc.flags.dont_auto_add_taxes = True
        doc.insert(ignore_permissions=True)
        doc.flags.ignore_permissions = True
        doc.submit()
    return doc


def opening_invoice(config, student, data, opening_account):
    from erpnext.accounts.doctype.opening_invoice_creation_tool.opening_invoice_creation_tool import (
        OpeningInvoiceCreationTool,
    )

    tool = OpeningInvoiceCreationTool(
        {
            "doctype": "Opening Invoice Creation Tool",
            "company": config.company,
            "cost_center": config.cost_center,
            "invoice_type": "Sales",
        }
    )
    row = frappe._dict(
        {
            "party_type": "Customer",
            "party": student.customer,
            "qty": 1,
            "currency": "PKR",
            "outstanding_amount": float(data.amount),
            "temporary_opening_account": opening_account,
            "posting_date": data.posting_date,
            "due_date": data.due_date,
            "item_name": "Imported receivable · " + data.source_reference,
            "cost_center": config.cost_center,
        }
    )
    values = tool.get_invoice_dict(row)
    values.update(
        currency="PKR",
        conversion_rate=1,
        debit_to=config.receivable_account,
        custom_daymark_student=student.name,
        remarks=data.reason + " · " + data.source_reference,
    )
    values.pop("invoice_number", None)
    return post(config, values, student=student)
