import frappe

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.fees.configuration import settings_for


def policy_for(campus):
    names = frappe.get_all(
        "Daymark Accounting Policy",
        filters={"campus": campus},
        order_by="version desc",
        limit=1,
        pluck="name",
    )
    require(
        names,
        "An owner must configure accounting approval limits and accounts first.",
        "NOT_CONFIGURED",
        409,
    )
    return frappe.get_doc("Daymark Accounting Policy", names[0])


def account_for(config, name, *, expense=False, opening=False):
    row = frappe.db.get_value(
        "Account",
        {"name": name, "company": config.company, "is_group": 0, "disabled": 0},
        ["name", "account_type", "account_currency", "root_type"],
        as_dict=True,
    )
    require(
        row and row.account_currency == "PKR",
        "Choose an active PKR account from this campus's company.",
        "FORBIDDEN",
        403,
    )
    if opening:
        require(
            row.account_type == "Temporary", "Opening balances require a Temporary Opening account."
        )
    elif expense:
        require(
            row.root_type == "Expense" and row.account_type not in {"Stock", "Cost of Goods Sold"},
            "Choose an operating expense account.",
        )
    else:
        require(
            row.account_type
            not in {
                "Receivable",
                "Payable",
                "Stock",
                "Fixed Asset",
                "Accumulated Depreciation",
                "Temporary",
            },
            "Use the matching subledger workflow for this control account.",
        )
        protected = [config.receivable_account, config.deposit_account]
        for record in frappe.get_all(
            "Daymark Finance Settings",
            filters={"company": config.company},
            fields=["receivable_account", "deposit_account"],
        ):
            protected.extend(record.values())
        for doctype, fields in [
            (
                "Daymark Payroll Settings",
                ["deposit_account", "payable_account", "advance_account", "tax_account"],
            )
        ]:
            if frappe.db.exists("DocType", doctype):
                meta = frappe.get_meta(doctype)
                fields = [f for f in fields if meta.has_field(f)]
                if fields:
                    for record in frappe.get_all(
                        doctype, filters={"company": config.company}, fields=fields
                    ):
                        protected.extend(record.values())
        require(name not in protected, "Use the deposit or payroll workflow for this account.")
    return row


def configure(data):
    access = authorize(data.campus, "accounting")
    require_roles(access, "Owner")

    def action():
        config = settings_for(access.campus)
        frappe.db.sql(
            "SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", access.campus
        )
        accounts = sorted(set(data.journal_accounts))
        for name in accounts:
            account_for(config, name)
        if data.opening_account:
            account_for(config, data.opening_account, opening=True)
        last = frappe.get_all(
            "Daymark Accounting Policy",
            filters={"campus": access.campus},
            fields=["version"],
            order_by="version desc",
            limit=1,
        )
        doc = insert_owned(
            "Daymark Accounting Policy",
            {
                "campus": access.campus,
                "version": last[0].version + 1 if last else 1,
                "principal_limit": str(data.principal_limit),
                "approval_days": data.approval_days,
                "journal_accounts": frappe.as_json(accounts),
                "opening_account": data.opening_account,
                "approved_by": access.user,
                "reason": data.reason,
            },
        )
        audit(
            access,
            "accounting.policy",
            doc.doctype,
            doc.name,
            {"version": doc.version, "reason": data.reason},
        )
        return {"policy": doc.name, "version": doc.version}

    return execute(
        access, "accounting.policy", data.idempotency_key, data.model_dump(mode="json"), action
    )
