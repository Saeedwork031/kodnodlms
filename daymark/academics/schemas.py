from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command


class MasterCommand(Command):
    kind: Literal["Course", "Room"]
    title: str = Field(min_length=2, max_length=80)
    capacity: int = Field(default=40, ge=1, le=1000)


class TeacherAssignment(Command):
    school_class: str
    teacher: str
    starts_on: date
    ends_on: date | None = None


class SessionCommand(Command):
    academic_year: str = Field(min_length=4, max_length=30)
    starts_on: date
    ends_on: date
    working_days: list[int] = Field(min_length=1, max_length=7)
    reason: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def valid_dates(self):
        if not 1 <= (self.ends_on - self.starts_on).days <= 400:
            raise ValueError("A session must last between 2 and 401 days.")
        if len(set(self.working_days)) != len(self.working_days) or any(
            d not in range(7) for d in self.working_days
        ):
            raise ValueError("Choose distinct valid working weekdays.")
        return self


class ActivateSession(Command):
    academic_year: str
    reason: str = Field(min_length=5, max_length=500)


class TermCommand(Command):
    academic_year: str
    title: str = Field(min_length=2, max_length=60)
    starts_on: date
    ends_on: date


class HolidayCommand(Command):
    academic_year: str
    school_date: date
    is_holiday: bool
    reason: str = Field(min_length=5, max_length=140)
