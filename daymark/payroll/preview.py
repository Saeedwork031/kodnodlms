import json
from decimal import Decimal

import frappe
from frappe.utils import getdate

from daymark.core.errors import require
from daymark.core.money import deposit_deduction, money
from daymark.employees.policies import policy_on, working_dates
from daymark.payroll.calculations import earned_salary
from daymark.payroll.configuration import settings_for
from daymark.staff_attendance.policies import month_bounds, period_record, snapshot


def balance(settings, employee, account, credit=False):
    rows = frappe.get_all(
        "GL Entry",
        filters={
            "company": settings.company,
            "account": account,
            "party_type": "Employee",
            "party": employee,
            "is_cancelled": 0,
        },
        fields=["debit", "credit"],
    )
    value = sum(
        (
            money(r.credit) - money(r.debit) if credit else money(r.debit) - money(r.credit)
            for r in rows
        ),
        Decimal(0),
    )
    return money(value)


def posted_rows(campus, employee):
    for run in frappe.get_all(
        "Daymark Payroll Run",
        filters={"campus": campus, "state": ["in", ["Posted", "Paid"]]},
        fields=["preview"],
    ):
        for row in frappe.parse_json(run.preview)["rows"]:
            if row["employee"] == employee:
                yield row


def advance_recovery(settings, employee, period):
    recovered = {}
    for row in posted_rows(settings.campus, employee):
        for item in row["advances"]:
            recovered[item["advance"]] = recovered.get(item["advance"], Decimal(0)) + money(
                item["amount"]
            )
    advances = frappe.get_all(
        "Daymark Salary Advance",
        filters={"campus": settings.campus, "employee": employee, "state": "Paid"},
        fields=["name", "amount", "installment", "first_period", "journal_entry"],
        order_by="posting_date, name",
    )
    remaining = sum(
        (money(a.amount) - recovered.get(a.name, Decimal(0)) for a in advances), Decimal(0)
    )
    require(
        remaining == balance(settings, employee, settings.advance_account),
        "Salary advances do not reconcile with the native ledger. Review the employee's advance account.",
        "CONFLICT",
        409,
    )
    return [
        {
            "advance": a.name,
            "journal_entry": a.journal_entry,
            "amount": str(
                min(money(a.installment), money(a.amount) - recovered.get(a.name, Decimal(0)))
            ),
        }
        for a in advances
        if a.first_period <= period and money(a.amount) > recovered.get(a.name, Decimal(0))
    ]


def build(campus, period, withholding):
    settings = settings_for(campus)
    start, end = month_bounds(period)
    require(
        not frappe.db.exists(
            "Daymark Payroll Run",
            {"campus": campus, "period": [">", period], "state": ["in", ["Posted", "Paid"]]},
        ),
        "Prepare payroll chronologically. Later posted payroll must be corrected through an adjustment or reversal.",
        "CONFLICT",
        409,
    )
    require(
        not frappe.db.exists(
            "Daymark Payroll Adjustment",
            {"campus": campus, "target_period": period, "state": "Pending"},
        ),
        "Review pending payroll corrections before preparing this month.",
        "CONFLICT",
        409,
    )
    staff_period = period_record(campus, period)
    require(
        staff_period and staff_period.state == "Finalized",
        "Finalize staff attendance before preparing payroll.",
        "CONFLICT",
        409,
    )
    frozen = snapshot(campus, period)
    require(
        not frozen["exceptions"] and frozen["fingerprint"] == staff_period.fingerprint,
        "Staff records changed after finalization. Review and finalize the month again.",
        "CONFLICT",
        409,
    )
    require(frozen["rows"], "No employees are eligible for this month.")
    policy = policy_on(campus, start)
    working = working_dates(policy, start, end)
    taxes = {r["employee"]: r for r in withholding}
    require(len(taxes) == len(withholding), "Each employee may have one withholding review.")
    employees = {r["employee"] for r in frozen["rows"]}
    require(set(taxes) <= employees, "Withholding contains an employee outside this payroll.")
    if settings.tax_mode == "Reviewed withholding":
        require(
            set(taxes) == employees,
            "Record a reviewed withholding amount and reason for every employee.",
            "NOT_CONFIGURED",
            409,
        )
    else:
        require(
            not any(money(r["amount"]) for r in withholding),
            "The synthetic no-tax fixture must have zero withholding.",
        )
    rows = []
    for employee in frozen["rows"]:
        name = employee["employee"]
        require(
            not frappe.db.exists(
                "Salary Slip",
                {
                    "employee": name,
                    "docstatus": ["<", 2],
                    "start_date": ["<=", end],
                    "end_date": [">=", start],
                },
            ),
            "A salary slip already covers this employee and month.",
            "CONFLICT",
            409,
        )
        contracts = frappe.get_all(
            "Daymark Contract",
            filters={"employee": name, "state": "Approved", "effective_from": ["<=", end]},
            fields=[
                "name",
                "kind",
                "effective_from",
                "effective_to",
                "basic_salary",
                "approved_by",
            ],
            order_by="effective_from",
        )
        row = {
            "employee": name,
            "employee_name": employee["employee_name"],
            "contracts": contracts,
            **earned_salary(
                employee, contracts, start, end, working, policy.daily_hours, policy.proration
            ),
        }
        confirmation = next((c for c in contracts if c.kind == "Confirmation"), None)
        collected = balance(settings, name, settings.deposit_account, credit=True)
        require(
            not frappe.db.exists(
                "GL Entry",
                {
                    "company": settings.company,
                    "account": settings.deposit_account,
                    "party_type": "Employee",
                    "party": name,
                    "is_cancelled": 0,
                    "posting_date": [">", end],
                },
            ),
            "Later deposit movements exist. Reconcile them before posting an earlier payroll month.",
            "CONFLICT",
            409,
        )
        require(
            collected >= 0,
            "Employee deposit liability is negative. Reconcile it before payroll.",
            "CONFLICT",
            409,
        )
        deposit = Decimal(0)
        deposit_policy = None
        if confirmation and (
            settings.deposit_timing == "Confirmation month"
            or getdate(confirmation.effective_from) <= start
        ):
            deposit_policy = policy_on(campus, confirmation.effective_from)
            deposit = deposit_deduction(
                confirmation.basic_salary,
                deposit_policy.deposit_cap,
                collected
                + sum(
                    (
                        money(r.amount)
                        for r in frappe.get_all(
                            "Daymark Deposit Return",
                            filters={"campus": campus, "employee": name, "state": "Paid"},
                            fields=["amount"],
                        )
                    ),
                    Decimal(0),
                ),
                deposit_policy.deposit_percent,
            )
        advances = advance_recovery(settings, name, period)
        adjustments = frappe.get_all(
            "Daymark Payroll Adjustment",
            filters={
                "campus": campus,
                "employee": name,
                "target_period": period,
                "state": "Approved",
            },
            fields=["name", "kind", "amount", "source_run", "reason"],
            order_by="name",
        )
        # A transport adapter is installed with the transport module. No client-supplied fare is accepted.
        transport = []
        if frappe.db.exists("DocType", "Daymark Rider Assignment"):
            from daymark.transport.billing import employee_charges

            transport = employee_charges(campus, name, period)
        earning = sum((money(a.amount) for a in adjustments if a.kind == "Earning"), Decimal(0))
        deduction = sum((money(a.amount) for a in adjustments if a.kind == "Deduction"), Decimal(0))
        amounts = {
            "deposit": deposit,
            "advance": sum((money(a["amount"]) for a in advances), Decimal(0)),
            "transport": sum((money(a["amount"]) for a in transport), Decimal(0)),
            "tax": money(taxes[name]["amount"]) if name in taxes else Decimal(0),
            "adjustment_earning": earning,
            "adjustment_deduction": deduction,
        }
        gross = money(row["earned_basic"]) + earning
        deductions = sum((v for k, v in amounts.items() if k != "adjustment_earning"), Decimal(0))
        require(
            gross >= deductions,
            "Deductions exceed earned salary. Review advances, withholding and adjustments before approval.",
            "CONFLICT",
            409,
        )
        row.update(
            {
                "amounts": {k: str(money(v)) for k, v in amounts.items()},
                "advances": advances,
                "transport": transport,
                "adjustments": adjustments,
                "deposit_collected": str(collected),
                "deposit_policy": deposit_policy.name if deposit_policy else None,
                "tax_review": taxes.get(
                    name, {"amount": "0", "reason": "Synthetic no-tax fixture"}
                ),
                "gross": str(gross),
                "deductions": str(deductions),
                "net": str(gross - deductions),
            }
        )
        rows.append(row)
    value = {
        "campus": campus,
        "period": period,
        "settings": settings.name,
        "staff_fingerprint": staff_period.fingerprint,
        "staff_revision": staff_period.revision,
        "policy": policy.name,
        "proration": policy.proration,
        "rows": rows,
        "totals": {
            k: str(sum((money(r[k]) for r in rows), Decimal(0)))
            for k in ["gross", "deductions", "net"]
        },
        "withholding": withholding,
    }
    # Canonical JSON also normalizes Frappe dates/Decimals before persisted comparison.
    return json.loads(frappe.as_json(value))
