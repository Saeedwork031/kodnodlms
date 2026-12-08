from decimal import Decimal

import frappe
from frappe.utils import getdate

from daymark.core.commands import stable_id
from daymark.core.documents import insert_owned
from daymark.core.errors import require
from daymark.employees.policies import leave_year, working_dates
from daymark.integrations.hrms.access import employee_read


def leave_type(policy, kind):
    name = "DM-" + kind + "-" + stable_id(policy.campus)[:16]
    if not frappe.db.exists("Leave Type", name):
        frappe.get_doc(
            {
                "doctype": "Leave Type",
                "leave_type_name": name,
                "is_lwp": int(kind == "Unpaid"),
                "include_holiday": 0,
                "allow_negative": 0,
                "is_carry_forward": 0,
                "custom_daymark_campus": policy.campus,
            }
        ).insert(ignore_permissions=True)
    return name


def entitlement(record, policy, day):
    start, end = leave_year(policy, day)
    name = frappe.db.get_value(
        "Daymark Leave Entitlement", {"employee": record.employee, "year_start": start}, "name"
    )
    if name:
        doc = frappe.get_doc("Daymark Leave Entitlement", name)
        require(
            doc.policy == policy.name,
            "This leave year already uses an approved policy. Change entitlement through a separate approved allocation adjustment.",
            "CONFLICT",
            409,
        )
        return doc
    require(
        policy.annual_paid_days > 0, "No paid leave is allocated by this policy.", "CONFLICT", 409
    )
    native = frappe.get_doc(
        {
            "doctype": "Leave Allocation",
            "employee": record.employee,
            "leave_type": leave_type(policy, "Paid"),
            "from_date": start,
            "to_date": end,
            "new_leaves_allocated": policy.annual_paid_days,
            "carry_forward": 0,
            "company": policy.company,
            "custom_daymark_campus": record.campus,
        }
    ).insert(ignore_permissions=True)
    native.flags.ignore_permissions = True
    native.submit()
    return insert_owned(
        "Daymark Leave Entitlement",
        {
            "campus": record.campus,
            "employee": record.employee,
            "policy": policy.name,
            "year_start": start,
            "year_end": end,
            "allocation": native.name,
        },
    )


def quantity(record, policy, data):
    require(data.from_date <= data.to_date, "Leave end must follow its start.")
    require(
        (data.to_date - data.from_date).days <= 62, "Split requests longer than 63 calendar days."
    )
    joining = getdate(frappe.db.get_value("Employee", record.employee, "date_of_joining"))
    require(
        data.from_date >= joining
        and (not record.exit_date or data.to_date <= getdate(record.exit_date)),
        "Leave must fall within employment dates.",
    )
    start, end = leave_year(policy, data.from_date)
    require(data.to_date <= end, "Split this request at the configured leave-year boundary.")
    dates = working_dates(policy, data.from_date, data.to_date)
    require(dates, "Leave must include a scheduled working day.")
    if data.hours:
        require(
            data.from_date == data.to_date and not data.half_day and not data.half_day_date,
            "Hourly leave uses one day without a half-day selection.",
        )
        require(
            data.hours <= Decimal(str(policy.daily_hours)), "Leave hours exceed the daily schedule."
        )
        return (data.hours / Decimal(str(policy.daily_hours))).quantize(Decimal("0.000001"))
    if data.half_day:
        require(data.half_day_date in dates, "Choose a working half-day within this request.")
    else:
        require(not data.half_day_date, "Half-day date requires a half-day request.")
    return Decimal(len(dates)) - (Decimal("0.5") if data.half_day else Decimal(0))


def check_balance(record, policy, day, requested, exclude=None):
    from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

    entitlement(record, policy, day)
    start, end = leave_year(policy, day)
    with employee_read(record.campus, record.employee):
        available = Decimal(
            str(
                get_leave_balance_on(
                    record.employee,
                    leave_type(policy, "Paid"),
                    day,
                    end,
                    consider_all_leaves_in_the_allocation_period=True,
                )
            )
        )
    pending = frappe.get_all(
        "Daymark Leave Request",
        filters={
            "employee": record.employee,
            "leave_kind": "Paid",
            "state": ["in", ["Pending", "Manager Approved"]],
            "from_date": ["between", [start, end]],
            "name": ["!=", exclude or ""],
        },
        pluck="requested_days",
    )
    require(
        available - sum(Decimal(str(v)) for v in pending) >= Decimal(str(requested)),
        "Insufficient paid leave after existing requests and validated leave.",
        "CONFLICT",
        409,
    )
