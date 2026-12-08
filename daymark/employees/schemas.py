from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class PolicyCommand(Command):
    title: str = Field(min_length=3, max_length=100)
    effective_from: date
    daily_hours: Decimal = Field(ge=1, le=12, decimal_places=2)
    leave_year_start_month: Literal[1, 3]
    annual_paid_days: Decimal = Field(ge=0, le=60, decimal_places=2)
    proration: Literal["Working Days", "Calendar Days"]
    deposit_percent: Decimal = Field(ge=0, le=100, decimal_places=2)
    deposit_cap: Decimal = Field(ge=0, le=10000000, decimal_places=2)


class EmployeeCommand(Command):
    first_name: str = Field(min_length=1, max_length=60)
    last_name: str = Field(default="", max_length=60)
    date_of_birth: date
    gender: str = Field(min_length=1, max_length=50)
    date_of_joining: date
    user: str | None = None
    manager: str
    employee_number: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")


class ContractCommand(Command):
    employee: str
    kind: Literal["Initial", "Revision", "Confirmation"]
    effective_from: date
    effective_to: date | None = None
    basic_salary: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    probation_until: date | None = None
    terms: str = Field(min_length=5, max_length=1000)


class ReviewCommand(Command):
    contract: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)


class ExitCommand(Command):
    employee: str
    expected_revision: int = Field(ge=1)
    exit_date: date
    reason: str = Field(min_length=5, max_length=500)
