from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class FinanceSetup(Command):
    company_name: str = Field(min_length=2, max_length=80)
    abbreviation: str = Field(min_length=2, max_length=8, pattern=r"^[A-Z0-9]+$")


class ChargeLine(Input):
    label: str = Field(min_length=2, max_length=100)
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    frequency: Literal["Monthly", "Admission", "Annual"] = "Monthly"
    months: list[int] = Field(
        default_factory=lambda: list(range(1, 13)), min_length=1, max_length=12
    )
    discountable: bool = True
    category: Literal["Fee", "Security"] = "Fee"
    waivable: bool = False

    @model_validator(mode="after")
    def validate_months(self):
        if any(month not in range(1, 13) for month in self.months) or len(set(self.months)) != len(
            self.months
        ):
            raise ValueError("Choose distinct calendar months from 1 through 12.")
        return self


class PolicyCommand(Command):
    school_class: str
    title: str = Field(min_length=2, max_length=100)
    effective_from: date
    effective_to: date | None = None
    billing_calendar: Literal["Unconfigured", "Monthly"] = "Unconfigured"
    invoice_day: int = Field(default=1, ge=1, le=31)
    due_day: int = Field(default=10, ge=1, le=31)
    due_month_offset: int = Field(default=0, ge=0, le=1)
    proration: Literal["Unconfigured", "Full Month", "Calendar Days"] = "Unconfigured"
    manual_discount_limit: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    sibling_discount: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    staff_discount: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    security_treatment: Literal["Unconfigured", "Fee Income", "Refundable Deposit"] = "Unconfigured"
    security_waiver: Literal["Unconfigured", "Allowed", "Forbidden"] = "Unconfigured"
    supersedes: str | None = None
    expected_version: int | None = Field(default=None, ge=1)
    reason: str = Field(default="", max_length=500)
    lines: list[ChargeLine] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def distinct_lines(self):
        labels = [line.label.strip().casefold() for line in self.lines]
        if len(labels) != len(set(labels)):
            raise ValueError("Each fee item must appear only once in a policy.")
        return self


class PlanCommand(Command):
    student: str
    policy: str
    effective_from: date
    effective_to: date | None = None
    discount_percent: Decimal = Field(default=Decimal(0), ge=0, le=100, decimal_places=2)
    discount_reason: str = Field(default="", max_length=500)
    discount_kind: Literal["Manual", "Sibling", "Staff"] = "Manual"
    sibling: str | None = None
    staff_parent: str | None = None
    waived_items: list[str] = Field(default_factory=list, max_length=20)
    supersedes: str | None = None
    expected_revision: int | None = Field(default=None, ge=1)
    existing_student: bool = True


class InvoiceCommand(Command):
    student: str
    label: str = Field(min_length=2, max_length=100)
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    posting_date: date
    due_date: date
    charge_reference: str = Field(min_length=3, max_length=100)


class PaymentCommand(Command):
    student: str
    invoice: str | None = None
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    posting_date: date
    method: Literal["Cash", "Bank"] = "Cash"
    reference: str = Field(default="", max_length=100)


class BillingCommand(Command):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    preview_fingerprint: str = Field(min_length=64, max_length=64)


class ReverseCommand(Command):
    document_type: Literal["Sales Invoice", "Payment Entry"]
    document_name: str
    reason: str = Field(min_length=5, max_length=500)
