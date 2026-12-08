from decimal import Decimal

from pydantic import Field

from daymark.core.schemas import Command, Input
from daymark.purchasing.schemas import QuantityLine


class SaleLine(Input):
    item: str
    quantity: int = Field(ge=1, le=1000)


class SaleCommand(Command):
    student: str
    pack: str | None = None
    pack_quantity: int = Field(default=1, ge=1, le=1000)
    lines: list[SaleLine] = Field(default_factory=list, max_length=100)
    invoice_now: bool = True
    reason: str = Field(min_length=5, max_length=500)


class InvoiceCommand(Command):
    sale: str


class ReturnCommand(Command):
    sale: str
    lines: list[QuantityLine] = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=5, max_length=500)


class AllocateCommand(Command):
    student: str
    credit_note: str
    invoice: str
    amount: Decimal = Field(gt=0, le=100000000, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)
