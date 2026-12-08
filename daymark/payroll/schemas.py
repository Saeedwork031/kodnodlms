from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command, Input


class SettingsCommand(Command):
    expense_account: str
    payable_account: str
    deposit_account: str
    advance_account: str
    transport_account: str
    tax_account: str
    cash_account: str
    tax_mode: Literal["Reviewed withholding", "Synthetic no tax"]
    deposit_timing: Literal["Confirmation month", "Next full month"]
    policy_reference: str = Field(min_length=10, max_length=1000)


class DemoSetup(Command):
    policy_reference: str = Field(min_length=10, max_length=1000)
    deposit_timing: Literal["Confirmation month", "Next full month"]


class Withholding(Input):
    employee: str
    amount: Decimal = Field(ge=0, le=10000000, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)


class PrepareCommand(Command):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    withholding: list[Withholding] = Field(default_factory=list, max_length=2000)
    reason: str = Field(min_length=5, max_length=500)


class ReviewCommand(Command):
    run: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject", "Pay", "Reverse"]
    reason: str = Field(min_length=5, max_length=500)
    posting_date: date | None = None
    payment_reference: str = Field(default="", max_length=100)


class AdvanceCommand(Command):
    employee: str
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    installment: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    posting_date: date
    first_period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    reason: str = Field(min_length=5, max_length=500)


class AdjustmentCommand(Command):
    employee: str
    source_run: str
    target_period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    kind: Literal["Earning", "Deduction"]
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)


class AuxiliaryReview(Command):
    kind: Literal["Advance", "Adjustment", "Deposit Return"]
    record: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject", "Reverse"]
    reason: str = Field(min_length=5, max_length=500)


class DepositReturnCommand(Command):
    employee: str
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    posting_date: date
    reason: str = Field(min_length=15, max_length=500)
