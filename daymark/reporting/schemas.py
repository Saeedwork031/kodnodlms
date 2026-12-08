from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input

ReportKind = Literal[
    "Attendance",
    "Lectures",
    "Fees",
    "Collections",
    "Stock",
    "Payroll",
    "Transport",
    "Trial Balance",
]


class ReportQuery(Input):
    report: ReportKind
    campuses: list[str] = Field(min_length=1, max_length=50)
    starts_on: date
    ends_on: date

    @model_validator(mode="after")
    def bounds(self):
        if not 0 <= (self.ends_on - self.starts_on).days <= 366:
            raise ValueError("Choose a date range of at most 367 days.")
        if len(set(self.campuses)) != len(self.campuses):
            raise ValueError("Choose each campus once.")
        return self


class CreateCommand(Command):
    query: ReportQuery


class CancelCommand(Command):
    job: str
    reason: str = Field(min_length=5, max_length=500)
