from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class PolicyCommand(Command):
    principal_limit: Decimal = Field(ge=0, le=10000000, decimal_places=2)
    approval_days: int = Field(ge=1, le=90)
    journal_accounts: list[str] = Field(min_length=1, max_length=50)
    opening_account: str | None = None
    reason: str = Field(min_length=5, max_length=500)


class JournalLine(Input):
    account: str
    debit: Decimal = Field(default=Decimal(0), ge=0, le=10000000, decimal_places=2)
    credit: Decimal = Field(default=Decimal(0), ge=0, le=10000000, decimal_places=2)

    @model_validator(mode="after")
    def one_side(self):
        if bool(self.debit) == bool(self.credit):
            raise ValueError("Each line needs either a positive debit or a positive credit.")
        return self


class RequestPayload(Input):
    kind: Literal["Expense", "Journal", "Opening", "CreditRefund", "AdvanceRefund", "Reverse"]
    posting_date: date
    source_reference: str = Field(min_length=3, max_length=100)
    reason: str = Field(min_length=5, max_length=500)
    amount: Decimal = Field(default=Decimal(0), ge=0, le=10000000, decimal_places=2)
    student: str | None = None
    account: str | None = None
    method: Literal["Cash", "Bank"] = "Cash"
    payment_reference: str = Field(default="", max_length=100)
    source_document: str | None = None
    due_date: date | None = None
    lines: list[JournalLine] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def complete(self):
        if self.kind == "Journal":
            if len(self.lines) < 2 or sum(r.debit for r in self.lines) != sum(
                r.credit for r in self.lines
            ):
                raise ValueError("Enter at least two balanced journal lines.")
            self.amount = sum(r.debit for r in self.lines)
        elif self.kind != "Reverse" and self.amount <= 0:
            raise ValueError("Enter a positive amount.")
        if self.kind in {"Opening", "CreditRefund", "AdvanceRefund"} and not self.student:
            raise ValueError("Choose the student account.")
        if self.kind in {"CreditRefund", "AdvanceRefund", "Reverse"} and not self.source_document:
            raise ValueError("Choose the source record.")
        if self.kind == "Opening" and (not self.due_date or self.due_date < self.posting_date):
            raise ValueError(
                "Opening invoices require a due date on or after the original invoice date."
            )
        if self.kind == "Expense" and not self.account:
            raise ValueError("Choose an expense account.")
        if self.method == "Bank" and not self.payment_reference:
            raise ValueError("Enter the bank transaction reference.")
        return self


class RequestCommand(Command):
    entry: RequestPayload


class DecisionCommand(Command):
    request: str
    revision: int = Field(ge=1)
    decision: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)


class AllocationCommand(Command):
    student: str
    receipt: str
    invoice: str
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)
