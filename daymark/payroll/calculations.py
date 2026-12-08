from datetime import date, timedelta
from decimal import Decimal

from daymark.core.errors import require
from daymark.core.money import money


def day(value):
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])


def earned_salary(row, contracts, start, end, working, daily_hours, proration):
    """One exact calculation from frozen records; round the period total once."""
    dates = [start + timedelta(days=n) for n in range((end - start).days + 1)]
    earning_dates = working if proration == "Working Days" else dates
    require(earning_dates, "The payroll calendar has no earning days.")
    denominator = Decimal(len(earning_dates))
    entries = {day(r["attendance_date"]): r for r in row["entries"]}
    joining, leaving = day(row["joining_date"]), day(row["exit_date"]) if row["exit_date"] else end
    gross, payable, absent, lwp = Decimal(0), Decimal(0), Decimal(0), Decimal(0)
    segments = {}
    for current in earning_dates:
        if not joining <= current <= leaving:
            continue
        candidates = [c for c in contracts if day(c["effective_from"]) <= current]
        contract = max(candidates, key=lambda c: day(c["effective_from"])) if candidates else None
        require(
            contract and (not contract["effective_to"] or current <= day(contract["effective_to"])),
            "An approved contract must cover every eligible earning date.",
            "CONFLICT",
            409,
        )
        fraction = Decimal(1)
        if current in working:
            entry = entries.get(current)
            require(entry, "Staff attendance is incomplete.", "CONFLICT", 409)
            leaves = [
                r for r in row["leave"] if day(r["from_date"]) <= current <= day(r["to_date"])
            ]
            unpaid = Decimal(0)
            for leave in leaves:
                if leave["leave_kind"] != "Unpaid":
                    continue
                unpaid += (
                    Decimal(str(leave["hours"])) / Decimal(str(daily_hours))
                    if leave["hours"]
                    else Decimal("0.5")
                    if leave["half_day"] and day(leave["half_day_date"]) == current
                    else Decimal(1)
                )
            if leaves:
                fraction -= unpaid
                lwp += unpaid
            else:
                fraction = {
                    "Present": Decimal(1),
                    "Absent": Decimal(0),
                    "Half Day": Decimal("0.5"),
                }.get(entry["status"])
                require(
                    fraction is not None,
                    "Attendance has leave without an approved Daymark source.",
                    "CONFLICT",
                    409,
                )
                absent += 1 - fraction
        require(
            Decimal(0) <= fraction <= Decimal(1), "The leave fraction exceeds the scheduled day."
        )
        payable += fraction
        gross += Decimal(str(contract["basic_salary"])) * fraction / denominator
        segment = segments.setdefault(
            contract["name"],
            {
                "contract": contract["name"],
                "basic_salary": str(money(contract["basic_salary"])),
                "from_date": str(current),
                "to_date": str(current),
                "payable_days": Decimal(0),
            },
        )
        segment["to_date"], segment["payable_days"] = (
            str(current),
            segment["payable_days"] + fraction,
        )
    return {
        "earned_basic": str(money(gross)),
        "total_working_days": str(denominator),
        "payment_days": str(payable),
        "absent_days": str(absent),
        "leave_without_pay": str(lwp),
        "segments": [{**s, "payable_days": str(s["payable_days"])} for s in segments.values()],
    }
