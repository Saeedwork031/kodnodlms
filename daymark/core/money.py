from decimal import ROUND_HALF_UP, Decimal

from daymark.core.errors import require

CENT = Decimal("0.01")


def money(value):
    amount = Decimal(str(value))
    require(amount.is_finite(), "Enter a finite amount.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def discounted(amount, percent):
    percent = Decimal(str(percent))
    require(Decimal(0) <= percent <= Decimal(100), "Discount must be between 0 and 100 percent.")
    gross = money(amount)
    discount = money(gross * percent / 100)
    return {"gross": gross, "discount": discount, "net": gross - discount}


def deposit_deduction(confirmation_basic, cap, collected, percent=10):
    remaining = max(Decimal(0), money(cap) - money(collected))
    return min(remaining, money(money(confirmation_basic) * Decimal(str(percent)) / 100))


def prorated(amount, eligible_days, days_in_period):
    require(0 <= eligible_days <= days_in_period and days_in_period > 0, "Invalid proration days.")
    return money(money(amount) * eligible_days / days_in_period)
