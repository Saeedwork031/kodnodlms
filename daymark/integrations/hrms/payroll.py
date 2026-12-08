"""Native HRMS payroll with an explicit, frozen Daymark proration input."""

import frappe
from frappe.utils import getdate

from daymark.core.errors import require
from daymark.core.money import money
from daymark.integrations.erpnext.finance import account_read_scope, ensure_open_period
from daymark.integrations.hrms.access import employee_read
from daymark.payroll.configuration import COMPONENTS
from daymark.staff_attendance.policies import month_bounds


class DaymarkSalarySlipMixin:
    def get_working_days_details(self, *args, **kwargs):
        if not self.custom_daymark_payroll_run:
            return super().get_working_days_details(*args, **kwargs)
        run = frappe.get_doc("Daymark Payroll Run", self.custom_daymark_payroll_run)
        require(
            run.campus == self.custom_daymark_campus and run.company == self.company,
            "The salary slip scope does not match its approved run.",
        )
        row = next(
            (r for r in frappe.parse_json(run.preview)["rows"] if r["employee"] == self.employee),
            None,
        )
        require(row, "The employee is not in this approved payroll snapshot.")
        for key in ["total_working_days", "payment_days", "absent_days", "leave_without_pay"]:
            setattr(self, key, float(row[key]))

    def is_rounding_total_disabled(self):
        return True if self.custom_daymark_payroll_run else super().is_rounding_total_disabled()

    def publish_update(self):
        if not self.custom_daymark_campus:
            return super().publish_update()

    def email_salary_slip(self, *args, **kwargs):
        if not self.custom_daymark_campus:
            return super().email_salary_slip(*args, **kwargs)


def submit(values):
    doc = frappe.get_doc(values).insert(ignore_permissions=True)
    doc.flags.ignore_permissions = True
    doc.submit()
    return doc


def salary_slip(settings, run, row):
    start, end = month_bounds(run.period)
    native_employee = frappe.get_doc("Employee", row["employee"])
    effective_start = max(start, getdate(native_employee.date_of_joining))
    effective_end = (
        min(end, getdate(native_employee.relieving_date)) if native_employee.relieving_date else end
    )
    common = {
        "employee": row["employee"],
        "company": settings.company,
        "custom_daymark_campus": settings.campus,
        "custom_daymark_payroll_run": run.name,
    }
    components = frappe.parse_json(settings.components)
    with (
        account_read_scope(settings.campus, settings.company, module="payroll"),
        employee_read(settings.campus, row["employee"]),
    ):
        assignment = submit(
            {
                "doctype": "Salary Structure Assignment",
                **common,
                "salary_structure": settings.salary_structure,
                "from_date": effective_start,
                "base": float(money(row["earned_basic"])),
                "currency": "PKR",
                "payroll_payable_account": settings.payable_account,
                "payroll_cost_centers": [{"cost_center": settings.cost_center, "percentage": 100}],
            }
        )
        additional = []
        for key, amount in row["amounts"].items():
            if money(amount):
                additional.append(
                    submit(
                        {
                            "doctype": "Additional Salary",
                            **common,
                            "salary_component": components[key],
                            "amount": float(money(amount)),
                            "type": COMPONENTS[key][0],
                            "payroll_date": effective_end,
                            "ref_doctype": "Daymark Payroll Run",
                            "ref_docname": run.name,
                        }
                    ).name
                )
        slip = submit(
            {
                "doctype": "Salary Slip",
                **common,
                "posting_date": end,
                "start_date": start,
                "end_date": end,
                "payroll_frequency": "Monthly",
                "salary_structure": settings.salary_structure,
                "currency": "PKR",
                "exchange_rate": 1,
            }
        )
        require(
            money(slip.gross_pay) == money(row["gross"])
            and money(slip.total_deduction) == money(row["deductions"])
            and money(slip.net_pay) == money(row["net"]),
            "The native salary slip differs from its approved preview. No payroll was posted.",
            "CONFLICT",
            409,
        )
    return {
        "employee": row["employee"],
        "salary_slip": slip.name,
        "assignment": assignment.name,
        "additional_salary": additional,
    }


def line(settings, account, amount, employee=None, *, debit=False, reference=None):
    values = {
        "account": account,
        "cost_center": settings.cost_center,
        "debit_in_account_currency" if debit else "credit_in_account_currency": float(
            money(amount)
        ),
        "exchange_rate": 1,
    }
    if employee:
        values.update(party_type="Employee", party=employee)
    if reference:
        values.update(reference_type="Journal Entry", reference_name=reference)
    return values


def journal(settings, day, rows, remark):
    ensure_open_period(settings.company, day)
    require(rows, "A journal requires a nonzero financial amount.")
    with account_read_scope(settings.campus, settings.company, module="payroll"):
        return submit(
            {
                "doctype": "Journal Entry",
                "voucher_type": "Journal Entry",
                "company": settings.company,
                "posting_date": day,
                "custom_daymark_campus": settings.campus,
                "user_remark": remark,
                "accounts": rows,
            }
        )


def accrue(settings, run, preview):
    rows = []
    for row in preview["rows"]:
        if money(row["gross"]):
            rows.append(line(settings, settings.expense_account, row["gross"], debit=True))
        if money(row["net"]):
            rows.append(line(settings, settings.payable_account, row["net"], row["employee"]))
        for key, amount in row["amounts"].items():
            if key != "adjustment_earning" and money(amount):
                rows.append(
                    line(
                        settings,
                        settings.get(COMPONENTS[key][1]),
                        amount,
                        None if key == "adjustment_deduction" else row["employee"],
                    )
                )
    return (
        journal(
            settings, month_bounds(run.period)[1], rows, "Daymark payroll accrual " + run.name
        ).name
        if rows
        else None
    )


def pay(settings, run, preview, day, reference):
    rows = [
        line(
            settings,
            settings.payable_account,
            r["net"],
            r["employee"],
            debit=True,
            reference=run.accrual_entry,
        )
        for r in preview["rows"]
        if money(r["net"])
    ]
    if not rows:
        return None
    rows.append(line(settings, settings.cash_account, preview["totals"]["net"]))
    return journal(
        settings, day, rows, "Daymark payroll payment " + run.name + " · " + reference
    ).name


def cancel(settings, doctype, name, employee=None):
    if not name:
        return
    doc = frappe.get_doc(doctype, name)
    require(
        doc.docstatus == 1 and doc.custom_daymark_campus == settings.campus,
        "The payroll document has changed. Reconcile it before reversing.",
        "CONFLICT",
        409,
    )
    ensure_open_period(
        settings.company, doc.get("posting_date") or doc.get("payroll_date") or doc.get("from_date")
    )
    with account_read_scope(settings.campus, settings.company, module="payroll"):
        doc.flags.ignore_permissions = True
        if employee:
            with employee_read(settings.campus, employee):
                doc.cancel()
        else:
            doc.cancel()
