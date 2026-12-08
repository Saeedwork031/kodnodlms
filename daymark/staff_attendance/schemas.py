from datetime import date
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command, Input


class Entry(Input):
    employee: str
    status: Literal["Present", "Absent", "Half Day"]


class MarkCommand(Command):
    attendance_date: date
    expected_revision: int = Field(ge=0)
    entries: list[Entry] = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=5, max_length=500)


class PeriodCommand(Command):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    expected_revision: int = Field(ge=0)
    action: Literal["Finalize", "Reopen"]
    reason: str = Field(min_length=5, max_length=500)
