"""School-owned legal-company preparation and explicit finance mapping."""

import frappe

from daymark.core.commands import audit, execute
from daymark.core.context import active_roles, authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require


def owner(campus):
    access = authorize(campus, "fees")
    require_roles(access, "Owner")
    return access


def manages_all(access, campuses):
    return access.user == "Administrator" or all(
        "Owner" in active_roles(access.user, c) for c in campuses
    )


def organization_owner(access):
    return manages_all(
        access, frappe.get_all("Daymark Campus", filters={"active": 1}, pluck="name")
    )


def company_allowed(access, company):
    campuses = frappe.get_all("Daymark Campus", filters={"company": company}, pluck="name")
    return access.campus in campuses or (
        manages_all(access, campuses) if campuses else organization_owner(access)
    )


def validate_company(access, company):
    require(
        company_allowed(access, company),
        "This legal company is outside your setup scope.",
        "FORBIDDEN",
        403,
    )
    require(
        frappe.db.get_value("Company", company, "default_currency") == "PKR",
        "Choose a configured PKR company for this school.",
    )


def options(campus, company=None):
    access = owner(campus)
    names = frappe.get_all(
        "Company", filters={"default_currency": "PKR"}, fields=["name", "abbr"], order_by="name"
    )
    names = [row for row in names if company_allowed(access, row.name)]
    setting = frappe.db.get_value("Daymark Finance Settings", {"campus": campus}, "name")
    current = frappe.get_doc("Daymark Finance Settings", setting) if setting else None
    fields = [
        "company",
        "cost_center",
        "receivable_account",
        "income_account",
        "cash_account",
        "bank_account",
        "deposit_account",
        "revision",
        "reason",
    ]
    result = {
        "companies": names,
        "current": {key: current.get(key) for key in fields} if current else None,
        "accounts": [],
        "cost_centers": [],
        "can_create_company": organization_owner(access),
        "can_create_cost_center": False,
    }
    if company:
        validate_company(access, company)
        used = frappe.get_all(
            "Daymark Campus",
            filters={"name": ["!=", campus], "company": company},
            pluck="cost_center",
        )
        result["cost_centers"] = frappe.get_all(
            "Cost Center",
            filters={
                "company": company,
                "is_group": 0,
                "disabled": 0,
                "name": ["not in", [item for item in used if item] or [""]],
            },
            fields=["name", "cost_center_name"],
            order_by="name",
        )
        result["accounts"] = frappe.get_all(
            "Account",
            filters={"company": company, "is_group": 0, "disabled": 0, "account_currency": "PKR"},
            fields=["name", "account_name", "root_type", "account_type"],
            order_by="name",
        )
        result["can_create_cost_center"] = True
    return result


def create_company(data):
    access = owner(data.campus)
    require(
        organization_owner(access),
        "Only an owner assigned to every active campus can create a legal company.",
        "FORBIDDEN",
        403,
    )

    def action():
        require(
            not frappe.db.exists("Company", data.company_name),
            "This company already exists. Select its approved accounts instead.",
            "CONFLICT",
            409,
        )
        campus = frappe.get_doc("Daymark Campus", access.campus)
        company = frappe.get_doc(
            {
                "doctype": "Company",
                "company_name": data.company_name,
                "abbr": data.abbreviation,
                "country": data.country,
                "default_currency": data.currency,
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Standard",
                "default_holiday_list": campus.holiday_list,
            }
        ).insert(ignore_permissions=True)
        if not campus.company:
            campus.company = company.name
            save_owned(campus)
        existing = frappe.get_all(
            "Fiscal Year",
            filters={
                "year_start_date": data.fiscal_start,
                "year_end_date": data.fiscal_end,
                "disabled": 0,
            },
            pluck="name",
        )
        suitable = [
            name
            for name in existing
            if not frappe.get_doc("Fiscal Year", name).companies
            or company.name
            in [row.company for row in frappe.get_doc("Fiscal Year", name).companies]
        ]
        if not suitable:
            frappe.get_doc(
                {
                    "doctype": "Fiscal Year",
                    "year": f"{company.abbr} {data.fiscal_start} {data.fiscal_end}",
                    "year_start_date": data.fiscal_start,
                    "year_end_date": data.fiscal_end,
                    "companies": [{"company": company.name}],
                }
            ).insert(ignore_permissions=True)
        # A named security-deposit liability is available for explicit selection.
        parent = frappe.db.get_value(
            "Account",
            {
                "company": company.name,
                "is_group": 1,
                "root_type": "Liability",
                "account_name": "Current Liabilities",
            },
            "name",
        )
        if parent:
            frappe.get_doc(
                {
                    "doctype": "Account",
                    "account_name": "School security deposits",
                    "company": company.name,
                    "parent_account": parent,
                    "root_type": "Liability",
                    "report_type": "Balance Sheet",
                    "account_currency": "PKR",
                }
            ).insert(ignore_permissions=True)
        audit(
            access,
            "finance.company_created",
            "Company",
            company.name,
            {
                "reason": data.reason,
                "fiscal_start": str(data.fiscal_start),
                "fiscal_end": str(data.fiscal_end),
                "currency": data.currency,
            },
        )
        return {"company": company.name}

    return execute(
        access, "finance.company", data.idempotency_key, data.model_dump(mode="json"), action
    )


def create_cost_center(data):
    access = owner(data.campus)

    def action():
        validate_company(access, data.company)
        parent = frappe.db.get_value(
            "Cost Center",
            {"company": data.company, "is_group": 1, "parent_cost_center": ["in", ["", None]]},
            "name",
        )
        if not parent:
            parent = frappe.db.get_value(
                "Cost Center", {"company": data.company, "is_group": 1}, "name"
            )
        require(parent, "The company needs a parent cost center.", "NOT_CONFIGURED", 409)
        doc = frappe.get_doc(
            {
                "doctype": "Cost Center",
                "company": data.company,
                "cost_center_name": data.label,
                "parent_cost_center": parent,
                "is_group": 0,
            }
        ).insert(ignore_permissions=True)
        audit(access, "finance.cost_center_created", doc.doctype, doc.name, {"reason": data.reason})
        return {"cost_center": doc.name}

    return execute(
        access, "finance.cost_center", data.idempotency_key, data.model_dump(mode="json"), action
    )


def configure(data):
    access = owner(data.campus)

    def action():
        validate_company(access, data.company)
        frappe.db.sql("SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE", data.company)
        frappe.db.sql("SELECT name FROM `tabDaymark Campus` WHERE name=%s FOR UPDATE", data.campus)
        existing = frappe.db.get_value("Daymark Finance Settings", {"campus": data.campus}, "name")
        current = frappe.get_doc("Daymark Finance Settings", existing) if existing else None
        require(
            data.expected_revision == (current.revision if current else 0),
            "Finance setup changed. Reload before confirming.",
            "CONFLICT",
            409,
        )
        if current:
            require(
                current.company == data.company,
                "A configured campus cannot switch legal companies. Use a reviewed migration.",
                "CONFLICT",
                409,
            )
            posted = any(
                frappe.db.exists(dt, {"custom_daymark_campus": data.campus, "docstatus": ["!=", 0]})
                for dt in ["Sales Invoice", "Payment Entry", "Journal Entry", "Purchase Invoice"]
            )
            if posted:
                require(
                    all(
                        current.get(key) == getattr(data, key)
                        for key in ["receivable_account", "cost_center"]
                    )
                    and (
                        not current.deposit_account
                        or current.deposit_account == data.deposit_account
                    ),
                    "Receivable, deposit and cost-center mappings are locked after posting. Use a reviewed migration.",
                    "CONFLICT",
                    409,
                )
        require(
            frappe.db.exists(
                "Cost Center",
                {"name": data.cost_center, "company": data.company, "is_group": 0, "disabled": 0},
            ),
            "Choose an active cost center in this company.",
        )
        require(
            not frappe.db.exists(
                "Daymark Campus",
                {
                    "name": ["!=", data.campus],
                    "company": data.company,
                    "cost_center": data.cost_center,
                },
            ),
            "This cost center belongs to another campus. Create a separate one.",
            "CONFLICT",
            409,
        )
        for key, root, kind in [
            ("receivable_account", "Asset", "Receivable"),
            ("income_account", "Income", None),
            ("cash_account", "Asset", "Cash"),
            ("bank_account", "Asset", "Bank"),
            ("deposit_account", "Liability", None),
        ]:
            name = getattr(data, key)
            if name:
                row = frappe.db.get_value(
                    "Account",
                    {
                        "name": name,
                        "company": data.company,
                        "is_group": 0,
                        "disabled": 0,
                        "account_currency": "PKR",
                    },
                    ["root_type", "account_type"],
                    as_dict=True,
                )
                require(
                    row and row.root_type == root and (not kind or row.account_type == kind),
                    f"Choose a valid {key.replace('_', ' ')} from the selected company.",
                )
                if key == "deposit_account":
                    require(
                        row.account_type not in {"Payable", "Temporary", "Tax"},
                        "Choose a dedicated security-deposit liability account.",
                    )
                    protected = frappe.get_all(
                        "Daymark Payroll Settings",
                        filters={"company": data.company},
                        fields=["deposit_account", "payable_account", "tax_account"],
                    )
                    require(
                        not any(name in entry.values() for entry in protected),
                        "Student security deposits cannot share a payroll control account.",
                    )
        values = data.model_dump(exclude={"idempotency_key", "expected_revision"}) | {
            "approved_by": access.user,
            "enabled": 1,
            "revision": data.expected_revision + 1,
        }
        if current:
            current.update(values)
            doc = save_owned(current)
        else:
            doc = insert_owned("Daymark Finance Settings", values)
        campus = frappe.get_doc("Daymark Campus", data.campus)
        campus.company, campus.cost_center = data.company, data.cost_center
        save_owned(campus)
        audit(
            access,
            "finance.configured",
            doc.doctype,
            doc.name,
            {"company": data.company, "revision": doc.revision, "reason": data.reason},
        )
        return {"company": data.company, "revision": doc.revision}

    return execute(
        access, "finance.configure", data.idempotency_key, data.model_dump(mode="json"), action
    )
