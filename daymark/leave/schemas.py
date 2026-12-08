from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class RequestCommand(Command):
    employee: str
    leave_kind: Literal["Paid", "Unpaid"]
    from_date: date
    to_date: date
    half_day: bool = False
    half_day_date: date | None = None
    hours: Decimal = Field(default=Decimal(0), ge=0, le=12, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)


class ReviewCommand(Command):
    request: str
    expected_revision: int = Field(ge=1)
    action: Literal["Manager Approve", "Validate", "Reject", "Withdraw", "Cancel"]
    reason: str = Field(min_length=5, max_length=500)
