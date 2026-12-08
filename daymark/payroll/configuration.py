import frappe

from daymark.core.commands import audit, execute, stable_id
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.fees.configuration import settings_for as finance_settings
from daymark.integrations.erpnext.finance import account_read_scope

ACCOUNT_ROOTS = {
    "expense_account": "Expense",
    "payable_account": "Liability",
    "deposit_account": "Liability",
    "advance_account": "Asset",
    "transport_account": "Income",
    "tax_account": "Liability",
    "cash_account": "Asset",
}
COMPONENTS = {
    "basic": ("Earning", "expense_account"),
    "deposit": ("Deduction", "deposit_account"),
    "advance": ("Deduction", "advance_account"),
    "transport": ("Deduction", "transport_account"),
    "tax": ("Deduction", "tax_account"),
    "adjustment_earning": ("Earning", "expense_account"),
    "adjustment_deduction": ("Deduction", "expense_account"),
}


def settings_for(campus):
    name = frappe.db.get_value("Daymark Payroll Settings", {"campus": campus}, "name")
    require(
        name, "Approve payroll accounts and the withholding policy first.", "NOT_CONFIGURED", 409
    )
    return frappe.get_doc("Daymark Payroll Settings", name)


def create_settings(access, values):
    require(
        not frappe.db.exists("Daymark Payroll Settings", {"campus": access.campus}),
        "Payroll settings already exist.",
        "CONFLICT",
        409,
    )
    finance = finance_settings(access.campus)
    require(
        frappe.db.get_value("Company", finance.company, "default_currency") == "PKR",
        "This payroll adapter currently requires PKR accounts.",
        "NOT_CONFIGURED",
        409,
    )
    if values["tax_mode"] == "Synthetic no tax":
        require(
            frappe.conf.daymark_demo
            and frappe.db.get_value("Daymark Campus", access.campus, "is_demo"),
            "No-tax fixtures are available only on synthetic sites.",
            "FORBIDDEN",
            403,
        )
    require(
        len({values[k] for k in ACCOUNT_ROOTS}) == len(ACCOUNT_ROOTS),
        "Payroll accounts must be distinct so liabilities and deductions reconcile separately.",
    )
    require(
        values["deposit_account"] != finance.deposit_account,
        "Employee deposits require a separate account from student deposits.",
    )
    for key, root in ACCOUNT_ROOTS.items():
        row = frappe.db.get_value(
            "Account",
            values[key],
            ["company", "is_group", "disabled", "root_type", "account_currency", "account_type"],
            as_dict=True,
        )
        require(
            row
            and row.company == finance.company
            and not row.is_group
            and not row.disabled
            and row.root_type == root
            and row.account_currency == "PKR",
            "Select active PKR accounts in the campus company with the correct accounting category.",
        )
        if key == "cash_account":
            require(row.account_type in {"Cash", "Bank"}, "Choose a cash or bank payment account.")
        if key == "payable_account":
            require(
                row.account_type == "Payable",
                "The payroll payable account must support Employee parties.",
            )
    components = {}
    with account_read_scope(access.campus, finance.company, module="payroll"):
        for key, (kind, account_key) in COMPONENTS.items():
            code = "DM-" + key + "-" + stable_id(access.campus)[:12]
            component = frappe.get_doc(
                {
                    "doctype": "Salary Component",
                    "salary_component": code,
                    "salary_component_abbr": "DM" + stable_id(access.campus, key)[:12],
                    "type": kind,
                    "depends_on_payment_days": 0,
                    "is_tax_applicable": 0,
                    "accounts": [{"company": finance.company, "account": values[account_key]}],
                }
            ).insert(ignore_permissions=True)
            components[key] = component.name
        structure = frappe.get_doc(
            {
                "doctype": "Salary Structure",
                "name": "Daymark monthly " + stable_id(access.campus),
                "company": finance.company,
                "currency": "PKR",
                "is_active": "Yes",
                "payroll_frequency": "Monthly",
                "custom_daymark_campus": access.campus,
                "earnings": [
                    {
                        "salary_component": components["basic"],
                        "amount_based_on_formula": 1,
                        "formula": "base",
                        "depends_on_payment_days": 0,
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        structure.flags.ignore_permissions = True
        structure.submit()
    config = insert_owned(
        "Daymark Payroll Settings",
        values
        | {
            "campus": access.campus,
            "company": finance.company,
            "cost_center": finance.cost_center,
            "salary_structure": structure.name,
            "components": frappe.as_json(components),
            "approved_by": access.user,
        },
    )
    audit(access, "payroll.configured", config.doctype, config.name, {"tax_mode": config.tax_mode})
    return {"settings": config.name}


def configure(data):
    access = authorize(data.campus, "payroll")
    require_roles(access, "Owner", "Principal")

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        return create_settings(access, data.model_dump(exclude={"campus", "idempotency_key"}))

    return execute(
        access, "payroll.configure", data.idempotency_key, data.model_dump(mode="json"), action
    )


def demo_setup(data):
    access = authorize(data.campus, "payroll")
    require_roles(access, "Owner")
    require(
        frappe.conf.daymark_demo
        and frappe.db.get_value("Daymark Campus", access.campus, "is_demo"),
        "Synthetic setup is unavailable on real school sites.",
        "FORBIDDEN",
        403,
    )

    def action():
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        finance = finance_settings(access.campus)
        values = {
            "cash_account": finance.cash_account,
            "tax_mode": "Synthetic no tax",
            "policy_reference": data.policy_reference,
            "deposit_timing": data.deposit_timing,
        }
        for key, root in ACCOUNT_ROOTS.items():
            if key == "cash_account":
                continue
            parent = frappe.db.get_value(
                "Account",
                {
                    "company": finance.company,
                    "root_type": root,
                    "is_group": 1,
                    "parent_account": ["is", "set"],
                },
                "name",
            )
            require(parent, "The company chart of accounts is incomplete.")
            values[key] = (
                frappe.get_doc(
                    {
                        "doctype": "Account",
                        "company": finance.company,
                        "account_name": "Staff "
                        + key.replace("_account", "").replace("_", " ")
                        + " "
                        + stable_id(access.campus),
                        "parent_account": parent,
                        "root_type": root,
                        "account_currency": "PKR",
                        "report_type": "Profit and Loss"
                        if root in {"Expense", "Income"}
                        else "Balance Sheet",
                        "account_type": "Payable" if key == "payable_account" else "",
                    }
                )
                .insert(ignore_permissions=True)
                .name
            )
        return create_settings(access, values)

    return execute(
        access, "payroll.demo_setup", data.idempotency_key, data.model_dump(mode="json"), action
    )
