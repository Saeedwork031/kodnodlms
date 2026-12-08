"""Native purchase, delivery and accounting operations for validated Daymark commands."""

import frappe
from frappe.utils import now_datetime, today

from daymark.integrations.erpnext.finance import account_read_scope, ensure_open_period


def post(access, config, module, values, *, customer=None, invoices=None):
    ensure_open_period(config.company, today())
    at = now_datetime()
    values.update(company=config.company, custom_daymark_campus=access.campus)
    if values["doctype"] != "Purchase Order":
        values.update(posting_date=at.date(), posting_time=str(at.time()), set_posting_time=1)
    items = [r["item_code"] for r in values.get("items", [])]
    with account_read_scope(
        access.campus,
        config.company,
        invoices,
        customer,
        module=module,
        items=items,
        purchase_invoices=[
            r["reference_name"]
            for r in values.get("references", [])
            if r["reference_doctype"] == "Purchase Invoice"
        ],
        supplier=values.get("supplier")
        or (values.get("party") if values.get("party_type") == "Supplier" else None),
    ):
        doc = frappe.get_doc(values).insert(ignore_permissions=True)
        doc.flags.ignore_permissions = True
        doc.submit()
    return doc


def terms(kind, party, config):
    selling = kind == "Customer"
    return {
        "customer" if selling else "supplier": party,
        "currency": "PKR",
        "conversion_rate": 1,
        "selling_price_list" if selling else "buying_price_list": "Standard Selling"
        if selling
        else "Standard Buying",
        "price_list_currency": "PKR",
        "plc_conversion_rate": 1,
        "ignore_pricing_rule": 1,
        "disable_rounded_total": 1,
        "cost_center": config.cost_center,
    }


def line(config, warehouse, item, quantity, rate):
    company = frappe.get_cached_doc("Company", config.company)
    return {
        "item_code": item,
        "qty": quantity,
        "rate": float(rate),
        "warehouse": warehouse,
        "uom": "Nos",
        "stock_uom": "Nos",
        "conversion_factor": 1,
        "cost_center": config.cost_center,
        "expense_account": company.default_expense_account,
        "income_account": config.income_account,
    }
