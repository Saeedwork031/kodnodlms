import frappe
from frappe.utils import getdate, today

from daymark.core.commands import audit, execute
from daymark.core.context import authorize, require_roles
from daymark.core.documents import insert_owned, save_owned
from daymark.core.errors import require
from daymark.integrations.erpnext import finance as erp

POSTERS = ("Owner", "Principal", "Accountant")


def settings_for(campus):
    name = frappe.db.get_value("Daymark Finance Settings", {"campus": campus, "enabled": 1}, "name")
    require(name, "Set up this campus’s accounts before posting fees.", "NOT_CONFIGURED", 409)
    return frappe.get_doc("Daymark Finance Settings", name)


def scoped_student(access, student_id, create_account=False):
    require(
        frappe.db.exists("Daymark Enrollment", {"campus": access.campus, "student": student_id}),
        "This student is unavailable.",
        "NOT_FOUND",
        404,
    )
    student = frappe.get_doc("Student", student_id)
    customer = frappe.db.get_value(
        "Daymark Student Account", {"campus": access.campus, "student": student_id}, "customer"
    )
    if not customer and student.custom_daymark_campus == access.campus:
        customer = student.customer
    if not customer and create_account:
        customer = (
            frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": student.student_name,
                    "customer_type": "Individual",
                    "customer_group": "Student",
                    "custom_daymark_campus": access.campus,
                }
            )
            .insert(ignore_permissions=True)
            .name
        )
    if create_account and not frappe.db.exists(
        "Daymark Student Account", {"campus": access.campus, "student": student_id}
    ):
        insert_owned(
            "Daymark Student Account",
            {"campus": access.campus, "student": student_id, "customer": customer},
        )
    if customer:
        require(
            frappe.db.get_value("Customer", customer, "custom_daymark_campus") == access.campus,
            "The student’s payer mapping needs review.",
            "CONFLICT",
            409,
        )
    student.customer = customer
    return student


def demo_setup(data):
    access = authorize(data.campus, "fees")
    require_roles(access, "Owner")
    require(
        frappe.conf.daymark_demo and frappe.db.get_value("Daymark Campus", data.campus, "is_demo"),
        "Demo accounting setup is available only on a synthetic site.",
        "FORBIDDEN",
        403,
    )

    def action():
        require(
            not frappe.db.exists("Daymark Finance Settings", {"campus": access.campus}),
            "This campus already has accounts configured.",
            "CONFLICT",
            409,
        )
        require(
            not frappe.db.exists("Company", data.company_name),
            "Choose a distinct legal company name for this demo.",
            "CONFLICT",
            409,
        )
        erp.ensure_school_masters()
        campus = frappe.get_doc("Daymark Campus", access.campus)
        company = frappe.get_doc(
            {
                "doctype": "Company",
                "company_name": data.company_name,
                "abbr": data.abbreviation,
                "country": "Pakistan",
                "default_currency": "PKR",
                "create_chart_of_accounts_based_on": "Standard Template",
                "chart_of_accounts": "Standard",
                "default_holiday_list": campus.holiday_list,
            }
        ).insert(ignore_permissions=True)
        company.reload()
        year = getdate(today()).year
        for y in (year - 1, year, year + 1):
            if not frappe.db.exists("Fiscal Year", str(y)):
                frappe.get_doc(
                    {
                        "doctype": "Fiscal Year",
                        "year": str(y),
                        "year_start_date": f"{y}-01-01",
                        "year_end_date": f"{y}-12-31",
                    }
                ).insert(ignore_permissions=True)

        def account(kind):
            return frappe.db.get_value(
                "Account", {"company": company.name, "is_group": 0, "account_type": kind}, "name"
            )

        income = company.default_income_account or account("Income Account")
        cash = company.default_cash_account or account("Cash")
        require(
            company.default_receivable_account and income and cash,
            "The chart of accounts is incomplete.",
        )
        deposit_parent = frappe.db.get_value(
            "Account",
            {
                "company": company.name,
                "is_group": 1,
                "root_type": "Liability",
                "account_name": "Current Liabilities",
            },
            "name",
        )
        deposit = frappe.get_doc(
            {
                "doctype": "Account",
                "account_name": "School security deposits",
                "company": company.name,
                "parent_account": deposit_parent,
                "root_type": "Liability",
                "report_type": "Balance Sheet",
                "account_currency": "PKR",
            }
        ).insert(ignore_permissions=True)
        config = insert_owned(
            "Daymark Finance Settings",
            {
                "campus": access.campus,
                "company": company.name,
                "cost_center": company.cost_center,
                "receivable_account": company.default_receivable_account,
                "income_account": income,
                "cash_account": cash,
                "deposit_account": deposit.name,
                "approved_by": access.user,
                "enabled": 1,
            },
        )
        campus.company = company.name
        campus.cost_center = company.cost_center
        campus.warehouse = company.default_warehouse
        save_owned(campus)
        audit(
            access,
            "finance.configured",
            config.doctype,
            config.name,
            {"company": company.name, "demo": True},
        )
        return {"company": company.name}

    return execute(
        access, "finance.demo_setup", data.idempotency_key, data.model_dump(mode="json"), action
    )
