from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command


class CompanyCommand(Command):
    company_name: str = Field(min_length=3, max_length=80)
    abbreviation: str = Field(min_length=2, max_length=8, pattern=r"^[A-Z0-9]+$")
    country: Literal["Pakistan"]
    currency: Literal["PKR"]
    fiscal_start: date
    fiscal_end: date
    reason: str = Field(min_length=10, max_length=500)

    @model_validator(mode="after")
    def fiscal_dates(self):
        if not 1 <= (self.fiscal_end - self.fiscal_start).days <= 366:
            raise ValueError("Choose a fiscal period of at most one year.")
        return self


class CostCenterCommand(Command):
    company: str
    label: str = Field(min_length=3, max_length=80)
    reason: str = Field(min_length=5, max_length=500)


class MappingCommand(Command):
    company: str
    cost_center: str
    receivable_account: str
    income_account: str
    cash_account: str
    bank_account: str | None = None
    deposit_account: str | None = None
    expected_revision: int = Field(ge=0)
    reason: str = Field(min_length=10, max_length=500)
