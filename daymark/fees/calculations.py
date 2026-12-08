"""Calendar and decimal fee calculations, independent of persistence."""

import calendar
from datetime import date
from decimal import Decimal

from daymark.core.errors import require
from daymark.core.money import discounted, money


def month_bounds(period):
    import re

    require(bool(re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period)), "Choose a valid billing month.")
    year, month = map(int, period.split("-"))
    require(1900 <= year <= 2200, "Choose a supported billing year.")
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def billing_dates(start, invoice_day, due_day, due_month_offset):
    def clamped(year, month, day):
        return date(year, month, min(day, calendar.monthrange(year, month)[1]))

    year, month = start.year, start.month + due_month_offset
    if month == 13:
        year, month = year + 1, 1
    posting = clamped(start.year, start.month, invoice_day)
    due = clamped(year, month, due_day)
    require(due >= posting, "The due date precedes the invoice date.")
    return posting, due


def amount_for(amount, percent, waived, frequency, days, month_days, proration):
    require(days > 0, "The charge has no eligible enrollment days.")
    factor = Decimal(1)
    if frequency == "Monthly" and days != month_days:
        require(
            proration in {"Full Month", "Calendar Days"},
            "Midmonth change requires an approved proration policy.",
            "NOT_CONFIGURED",
            409,
        )
        if proration == "Calendar Days":
            factor = Decimal(days) / month_days
    gross = money(money(amount) * factor)
    result = discounted(gross, 100 if waived else percent)
    return {
        **{k: str(v) for k, v in result.items()},
        "eligible_days": days,
        "month_days": month_days,
        "proration": proration,
        "waived": bool(waived),
    }
