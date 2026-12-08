"""Native stock posting; ERPNext owns valuation, stock ledger, and GL effects."""

from contextvars import ContextVar

import frappe
from frappe.utils import now_datetime

from daymark.integrations.erpnext.finance import account_read_scope, ensure_open_period

_posting_scope = ContextVar("daymark_stock_posting", default=None)


def post(access, config, values):
    at = now_datetime()
    ensure_open_period(config.company, at.date())
    values.update(
        company=config.company,
        custom_daymark_campus=access.campus,
        posting_date=at.date(),
        posting_time=str(at.time()),
        set_posting_time=1,
    )
    items = [r["item_code"] for r in values["items"]]
    with account_read_scope(access.campus, config.company, module="inventory", items=items):
        token = _posting_scope.set(
            {
                "campus": access.campus,
                "company": config.company,
                "warehouse": config.warehouse,
                "items": items,
            }
        )
        try:
            doc = frappe.get_doc(values).insert(ignore_permissions=True)
            doc.flags.ignore_permissions = True
            doc.submit()
        finally:
            _posting_scope.reset(token)
    return doc


class DaymarkStockReconciliationMixin:
    def remove_items_with_no_change(self):
        scope = _posting_scope.get()
        if not scope:
            return super().remove_items_with_no_change()
        from erpnext.stock.doctype.inventory_dimension.inventory_dimension import (
            get_inventory_dimensions,
        )
        from erpnext.stock.utils import _get_stock_balance

        from daymark.core.errors import require

        require(
            self.custom_daymark_campus == scope["campus"] and self.company == scope["company"],
            "Invalid stock reconciliation scope.",
            "FORBIDDEN",
            403,
        )
        require(
            not get_inventory_dimensions(),
            "Inventory dimensions need an explicit Daymark adapter before physical counts can be posted.",
            "NOT_CONFIGURED",
            409,
        )
        # The upstream RPC helper demands a broad Desk write role. For these already
        # approved non-serial/non-batch rows, use its pinned stock-read primitive.
        # Native validation, quantity/value calculation, submission and GL posting remain intact.
        self.difference_amount = 0
        for row in self.items:
            require(
                row.item_code in scope["items"] and row.warehouse == scope["warehouse"],
                "Invalid count row scope.",
                "FORBIDDEN",
                403,
            )
            serial, batch = frappe.db.get_value(
                "Item", row.item_code, ["has_serial_no", "has_batch_no"]
            )
            require(
                not serial and not batch,
                "Serial and batch items require a dedicated count workflow.",
            )
            qty, rate = _get_stock_balance(
                row.item_code,
                row.warehouse,
                self.posting_date,
                self.posting_time,
                with_valuation_rate=True,
            )
            row.current_qty = qty
            row.current_valuation_rate = rate
            self.calculate_difference_amount(row, {"qty": qty, "rate": rate})


def move(access, config, kind, rows, reason, target=None):
    if not frappe.db.exists("Stock Entry Type", kind):
        frappe.get_doc({"doctype": "Stock Entry Type", "name": kind, "purpose": kind}).insert(
            ignore_permissions=True
        )
    cost_center = frappe.db.get_value("Daymark Campus", access.campus, "cost_center")
    return post(
        access,
        config,
        {
            "doctype": "Stock Entry",
            "stock_entry_type": kind,
            "purpose": kind,
            "remarks": reason,
            "items": [
                {
                    "item_code": r["item"],
                    "qty": r["quantity"],
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "s_warehouse": config.warehouse if kind != "Material Receipt" else None,
                    "t_warehouse": target.warehouse
                    if target
                    else config.warehouse
                    if kind == "Material Receipt"
                    else None,
                    "basic_rate": float(r["unit_cost"]) if r.get("unit_cost") is not None else 0,
                    "set_basic_rate_manually": int(kind == "Material Receipt"),
                    "expense_account": config.adjustment_account,
                    "cost_center": cost_center,
                }
                for r in rows
            ],
        },
    )


def reconcile(access, config, rows):
    return post(
        access,
        config,
        {
            "doctype": "Stock Reconciliation",
            "purpose": "Stock Reconciliation",
            "expense_account": config.adjustment_account,
            "cost_center": frappe.db.get_value("Daymark Campus", access.campus, "cost_center"),
            "items": [
                {
                    "item_code": r["item"],
                    "warehouse": config.warehouse,
                    "qty": r["counted_quantity"],
                    "valuation_rate": float(r["valuation_rate"]),
                }
                for r in rows
            ],
        },
    )
