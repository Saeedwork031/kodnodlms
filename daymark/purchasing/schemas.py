from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class SupplierCommand(Command):
    title: str = Field(min_length=2, max_length=100)


class PurchaseLine(Input):
    item: str
    quantity: int = Field(ge=1, le=10000)
    unit_cost: Decimal = Field(gt=0, le=10000000, decimal_places=2)


class RequestCommand(Command):
    supplier: str
    needed_on: date
    reason: str = Field(min_length=5, max_length=500)
    pack: str | None = None
    pack_quantity: int | None = Field(default=None, ge=1, le=1000)
    lines: list[PurchaseLine] = Field(min_length=1, max_length=100)
    urgent: bool = False

    @model_validator(mode="after")
    def distinct(self):
        if len({r.item for r in self.lines}) != len(self.lines):
            raise ValueError("Each component must appear once.")
        if bool(self.pack) != bool(self.pack_quantity):
            raise ValueError("A pack selection requires its quantity.")
        return self


class ApprovalCommand(Command):
    request: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)


class QuantityLine(Input):
    source_line: str
    quantity: int = Field(ge=1, le=10000)


class ReceiptCommand(Command):
    request: str
    lines: list[QuantityLine] = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=5, max_length=500)


class ReturnCommand(ReceiptCommand):
    receipt: str


class BillCommand(ReceiptCommand):
    receipt: str
    bill_number: str = Field(min_length=1, max_length=80)
    bill_date: date
    due_date: date


class PayCommand(Command):
    request: str
    invoice: str
    amount: Decimal = Field(gt=0, le=100000000, decimal_places=2)
    method: Literal["Cash", "Bank"]
    reference: str = Field(min_length=3, max_length=100)


class UrgentPolicyCommand(Command):
    effective_from: date
    urgent_enabled: bool
    urgent_limit: Decimal = Field(ge=0, le=100000000, decimal_places=2)
    expected_version: int = Field(ge=0)
    reason: str = Field(min_length=15, max_length=1000)
