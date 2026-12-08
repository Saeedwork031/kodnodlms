import frappe

from daymark.core.context import authorize
from daymark.core.errors import require
from daymark.core.money import money
from daymark.employees.policies import profile
from daymark.payroll.preview import balance
from daymark.payroll.services import scoped_run
from daymark.staff_attendance.policies import period_record


def preparation(campus, period):
    authorize(campus, "payroll")
    doc = period_record(campus, period)
    require(
        doc and doc.state == "Finalized",
        "Finalize staff attendance for this month first.",
        "CONFLICT",
        409,
    )
    return {
        "period": period,
        "employees": [
            {"employee": r["employee"], "employee_name": r["employee_name"]}
            for r in frappe.parse_json(doc.snapshot)["rows"]
        ],
    }


def workspace(campus):
    access = authorize(campus, "payroll")
    settings_name = frappe.db.get_value("Daymark Payroll Settings", {"campus": campus}, "name")
    settings = frappe.get_doc("Daymark Payroll Settings", settings_name) if settings_name else None
    profiles = frappe.get_all(
        "Daymark Employee Profile",
        filters={"campus": campus},
        fields=["employee", "user"],
        order_by="employee",
        limit=2000,
    )
    return {
        "roles": sorted(access.roles),
        "user": access.user,
        "settings": {
            "tax_mode": settings.tax_mode,
            "deposit_timing": settings.deposit_timing,
            "policy_reference": settings.policy_reference,
        }
        if settings
        else None,
        "is_demo": bool(
            frappe.conf.daymark_demo and frappe.db.get_value("Daymark Campus", campus, "is_demo")
        ),
        "employees": [
            {
                "employee": r.employee,
                "employee_name": frappe.db.get_value("Employee", r.employee, "employee_name"),
                "deposit_balance": str(
                    balance(settings, r.employee, settings.deposit_account, credit=True)
                )
                if settings
                else None,
                "advance_balance": str(balance(settings, r.employee, settings.advance_account))
                if settings
                else None,
            }
            for r in profiles
        ],
        "periods": frappe.get_all(
            "Daymark Staff Period",
            filters={"campus": campus},
            fields=["period", "state"],
            order_by="period desc",
            limit=36,
        ),
        "runs": frappe.get_all(
            "Daymark Payroll Run",
            filters={"campus": campus},
            fields=["name", "period", "version", "state", "revision", "prepared_by", "approved_by"],
            order_by="period desc, version desc",
            limit=100,
        ),
        "deposit_returns": frappe.get_all(
            "Daymark Deposit Return",
            filters={"campus": campus},
            fields=[
                "name",
                "employee",
                "amount",
                "posting_date",
                "state",
                "revision",
                "requested_by",
                "reason",
                "journal_entry",
            ],
            order_by="creation desc",
            limit=100,
        ),
        "advances": frappe.get_all(
            "Daymark Salary Advance",
            filters={"campus": campus},
            fields=[
                "name",
                "employee",
                "amount",
                "installment",
                "first_period",
                "state",
                "revision",
                "requested_by",
                "reason",
                "journal_entry",
            ],
            order_by="creation desc",
            limit=100,
        ),
        "adjustments": frappe.get_all(
            "Daymark Payroll Adjustment",
            filters={"campus": campus},
            fields=[
                "name",
                "employee",
                "amount",
                "kind",
                "target_period",
                "source_run",
                "state",
                "revision",
                "requested_by",
                "reason",
            ],
            order_by="creation desc",
            limit=100,
        ),
        "accounts": frappe.get_all(
            "Account",
            filters={
                "company": frappe.db.get_value("Daymark Campus", campus, "company"),
                "is_group": 0,
                "disabled": 0,
            },
            fields=["name", "root_type", "account_type"],
            order_by="name",
            limit=1000,
        )
        if not settings
        else [],
    }


def detail(campus, run):
    access = authorize(campus, "payroll")
    doc = scoped_run(campus, run)
    return {
        "name": doc.name,
        "period": doc.period,
        "version": doc.version,
        "state": doc.state,
        "revision": doc.revision,
        "prepared_by": doc.prepared_by,
        "approved_by": doc.approved_by,
        "paid_by": doc.paid_by,
        "preview": frappe.parse_json(doc.preview),
        "native_documents": frappe.parse_json(doc.native_documents),
        "accrual_entry": doc.accrual_entry,
        "payment_entry": doc.payment_entry,
        "payment_reference": doc.payment_reference,
        "can_approve": bool(access.roles & {"Owner", "Principal"})
        and doc.prepared_by != access.user
        and not any(
            profile(campus, r["employee"]).user == access.user
            for r in frappe.parse_json(doc.preview)["rows"]
        ),
        "can_pay": bool(access.roles & {"Owner", "Principal", "Accountant"}),
        "reason": doc.reason,
    }


def payslips(campus):
    access = authorize(campus)
    employee = frappe.db.get_value(
        "Daymark Employee Profile", {"campus": campus, "user": access.user}, "employee"
    )
    require(employee, "No employee profile is linked to your account.", "NOT_FOUND", 404)
    results = []
    for run in frappe.get_all(
        "Daymark Payroll Run",
        filters={"campus": campus, "state": ["in", ["Posted", "Paid", "Reversed"]]},
        fields=["name", "period", "state", "preview", "native_documents"],
        order_by="period desc, version desc",
        limit=100,
    ):
        row = next(
            (r for r in frappe.parse_json(run.preview)["rows"] if r["employee"] == employee), None
        )
        if row:
            native = next(
                (r for r in frappe.parse_json(run.native_documents) if r["employee"] == employee),
                {},
            )
            results.append(
                {
                    "run": run.name,
                    "period": run.period,
                    "state": run.state,
                    "salary_slip": native.get("salary_slip"),
                    "employee_name": row["employee_name"],
                    "earned_basic": row["earned_basic"],
                    "amounts": row["amounts"],
                    "gross": str(money(row["gross"])),
                    "net": str(money(row["net"])),
                    "deductions": row["deductions"],
                    "payment_days": row["payment_days"],
                    "total_working_days": row["total_working_days"],
                }
            )
    return {"rows": results}
