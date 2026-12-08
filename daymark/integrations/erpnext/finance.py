"""Explicit ERPNext document adapters. No direct GL or payment-ledger writes."""

from contextlib import contextmanager

import frappe
from frappe.utils import getdate, today

from daymark.core.errors import require
from daymark.core.money import money


def ensure_school_masters():
    """Minimal supported masters, normally created by ERPNext's setup wizard."""
    records = [
        ("Item Group", "All Item Groups", {"item_group_name": "All Item Groups", "is_group": 1}),
        ("Warehouse Type", "Transit", {"name": "Transit"}),
        ("UOM", "Nos", {"uom_name": "Nos", "must_be_whole_number": 1}),
        (
            "Item Group",
            "Services",
            {"item_group_name": "Services", "parent_item_group": "All Item Groups"},
        ),
        (
            "Price List",
            "Standard Selling",
            {"price_list_name": "Standard Selling", "selling": 1, "enabled": 1, "currency": "PKR"},
        ),
        (
            "Price List",
            "Standard Buying",
            {"price_list_name": "Standard Buying", "buying": 1, "enabled": 1, "currency": "PKR"},
        ),
        ("Party Type", "Customer", {"party_type": "Customer", "account_type": "Receivable"}),
        ("Party Type", "Supplier", {"party_type": "Supplier", "account_type": "Payable"}),
        ("Party Type", "Employee", {"party_type": "Employee", "account_type": "Payable"}),
        ("Mode of Payment", "Cash", {"mode_of_payment": "Cash", "type": "Cash"}),
    ]
    for doctype, name, values in records:
        if not frappe.db.exists(doctype, name):
            doc = frappe.get_doc({"doctype": doctype, **values})
            if doctype == "Item Group" and name == "All Item Groups":
                doc.flags.ignore_mandatory = True
            doc.insert(ignore_permissions=True)


def post_document(values):
    references = [
        r["reference_name"]
        for r in values.get("references", [])
        if r["reference_doctype"] == "Sales Invoice"
    ]
    customer = values.get("customer") or values.get("party")
    with account_read_scope(
        values["custom_daymark_campus"], values["company"], references, customer
    ):
        doc = frappe.get_doc(values).insert(ignore_permissions=True)
        doc.flags.ignore_permissions = True
        doc.submit()
    return doc


@contextmanager
def account_read_scope(
    campus,
    company,
    invoices=None,
    customer=None,
    *,
    module="fees",
    items=None,
    purchase_invoices=None,
    supplier=None,
    journals=None,
):
    from daymark.core.context import authorize

    authorize(campus, module)
    require(
        frappe.db.get_value("Daymark Campus", campus, "company") == company,
        "The company is not configured for this campus.",
        "FORBIDDEN",
        403,
    )
    previous = frappe.flags.get("daymark_account_read")
    if customer:
        require(
            frappe.db.exists("Customer", {"name": customer, "custom_daymark_campus": campus}),
            "The payer is not available in this campus.",
            "FORBIDDEN",
            403,
        )
    if supplier:
        require(
            frappe.db.exists("Supplier", {"name": supplier, "custom_daymark_campus": campus}),
            "The supplier is not available in this campus.",
            "FORBIDDEN",
            403,
        )
    frappe.flags.daymark_account_read = {
        "campus": campus,
        "company": company,
        "invoices": invoices or [],
        "customer": customer,
        "items": items or [],
        "purchase_invoices": purchase_invoices or [],
        "supplier": supplier,
        "journals": journals or [],
    }
    try:
        yield
    finally:
        frappe.flags.daymark_account_read = previous


def ensure_open_period(company, day):
    require(getdate(day) <= getdate(today()), "Choose today or an earlier posting date.")
    locked = frappe.db.get_value("Company", company, "accounts_frozen_till_date")
    require(
        not locked or getdate(day) > getdate(locked),
        "This accounting period is closed.",
        "CONFLICT",
        409,
    )
    closed = frappe.get_all(
        "Period Closing Voucher",
        filters={"company": company, "docstatus": 1, "period_end_date": [">=", day]},
        limit=1,
    )
    require(not closed, "A period closing voucher covers this date.", "CONFLICT", 409)


def service_item(campus, label):
    from daymark.core.commands import stable_id

    code = "DM-FEE-" + stable_id(campus, label)[:14]
    if not frappe.db.exists("Item", code):
        frappe.get_doc(
            {
                "doctype": "Item",
                "item_code": code,
                "item_name": label,
                "item_group": "Services",
                "stock_uom": "Nos",
                "is_stock_item": 0,
                "is_sales_item": 1,
                "is_purchase_item": 0,
                "custom_daymark_campus": campus,
                "description": label,
            }
        ).insert(ignore_permissions=True)
    return code


def invoice(settings, student, posting_date, due_date, items, remarks=""):
    ensure_open_period(settings.company, posting_date)
    require(
        getdate(due_date) >= getdate(posting_date), "Due date must not be before the invoice date."
    )
    return post_document(
        {
            "doctype": "Sales Invoice",
            "naming_series": "ACC-SINV-.YYYY.-",
            "customer": student.customer,
            "company": settings.company,
            "posting_date": posting_date,
            "set_posting_time": 1,
            "due_date": due_date,
            "currency": "PKR",
            "conversion_rate": 1,
            "selling_price_list": "Standard Selling",
            "price_list_currency": "PKR",
            "plc_conversion_rate": 1,
            "ignore_pricing_rule": 1,
            "debit_to": settings.receivable_account,
            "cost_center": settings.cost_center,
            "custom_daymark_campus": settings.campus,
            "custom_daymark_student": student.name,
            "update_stock": 0,
            "disable_rounded_total": 1,
            "remarks": remarks,
            "items": [
                {
                    "item_code": row["item"],
                    "qty": 1,
                    "rate": float(money(row["net"])),
                    "income_account": row.get("income_account") or settings.income_account,
                    "cost_center": settings.cost_center,
                }
                for row in items
            ],
        }
    )


def receipt(settings, student, amount, posting_date, account, invoice_doc=None, reference=""):
    ensure_open_period(settings.company, posting_date)
    references = []
    if invoice_doc:
        require(
            invoice_doc.docstatus == 1 and not invoice_doc.is_return, "Choose a posted fee invoice."
        )
        require(
            money(amount) <= money(invoice_doc.outstanding_amount),
            "Payment exceeds the remaining invoice balance. Record an advance separately.",
        )
        references.append(
            {
                "reference_doctype": "Sales Invoice",
                "reference_name": invoice_doc.name,
                "total_amount": invoice_doc.grand_total,
                "outstanding_amount": invoice_doc.outstanding_amount,
                "allocated_amount": float(money(amount)),
            }
        )
    return post_document(
        {
            "doctype": "Payment Entry",
            "naming_series": "ACC-PAY-.YYYY.-",
            "payment_type": "Receive",
            "posting_date": posting_date,
            "company": settings.company,
            "party_type": "Customer",
            "party": student.customer,
            "paid_from": settings.receivable_account,
            "paid_to": account,
            "paid_from_account_currency": "PKR",
            "paid_to_account_currency": "PKR",
            "paid_amount": float(money(amount)),
            "received_amount": float(money(amount)),
            "source_exchange_rate": 1,
            "target_exchange_rate": 1,
            "cost_center": settings.cost_center,
            "reference_no": reference or "Cash receipt",
            "reference_date": posting_date,
            "custom_daymark_campus": settings.campus,
            "custom_daymark_student": student.name,
            "references": references,
        }
    )
