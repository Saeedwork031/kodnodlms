from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class CatalogQuery(Input):
    q: str = Field(default="", max_length=100)
    page: int = Field(default=1, ge=1, le=10000)


class ConfigureCommand(Command):
    warehouse_name: str = Field(min_length=2, max_length=80)
    adjustment_account: str = Field(min_length=1, max_length=140)


class CatalogCommand(Command):
    sku: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{1,39}$")
    title: str = Field(min_length=2, max_length=100)
    selling_price: Decimal = Field(gt=0, le=10000000, decimal_places=2)


class PriceCommand(Command):
    catalog_item: str
    expected_revision: int = Field(ge=1)
    selling_price: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    reason: str = Field(min_length=5, max_length=500)


class ReorderCommand(Command):
    item: str
    expected_version: int = Field(ge=0)
    reorder_at: int = Field(ge=0, le=1000000)
    target_quantity: int = Field(gt=0, le=1000000)
    reason: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def check_target(self):
        if self.target_quantity <= self.reorder_at:
            raise ValueError("Target stock must exceed the reorder level.")
        return self


class StockLine(Input):
    item: str
    quantity: int = Field(ge=1, le=10000)
    unit_cost: Decimal | None = Field(default=None, gt=0, le=10000000, decimal_places=2)


class MoveCommand(Command):
    kind: Literal["Material Receipt", "Material Issue", "Material Transfer"]
    target_campus: str | None = None
    reason: str = Field(min_length=5, max_length=500)
    lines: list[StockLine] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_lines(self):
        if len({r.item for r in self.lines}) != len(self.lines):
            raise ValueError("Stock lines must have distinct items.")
        if self.kind == "Material Receipt" and any(r.unit_cost is None for r in self.lines):
            raise ValueError("Every receipt line needs its approved unit cost.")
        if self.kind != "Material Receipt" and any(r.unit_cost is not None for r in self.lines):
            raise ValueError("Issue and transfer valuation comes from the stock ledger.")
        if (self.kind == "Material Transfer") != bool(self.target_campus):
            raise ValueError("Choose a destination only for a transfer.")
        return self


class CountLine(Input):
    item: str
    counted_quantity: int = Field(ge=0, le=1000000)


class CountCommand(Command):
    expected_revision: int = Field(default=0, ge=0)
    rows: list[CountLine] = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=5, max_length=500)


class CountReview(Command):
    count: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)
