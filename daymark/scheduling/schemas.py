from datetime import date, time
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command


class ScheduleCommand(Command):
    school_class: str
    teacher: str
    course: str
    room: str
    school_date: date
    starts_at: time
    ends_at: time
    repeat_weeks: int = Field(default=1, ge=1, le=16)

    @model_validator(mode="after")
    def valid_times(self):
        if self.starts_at >= self.ends_at:
            raise ValueError("End time must be after start time.")
        return self


class LessonCommand(Command):
    lesson: str
    expected_revision: int = Field(ge=1)
    state: Literal["Delivered", "Missed", "Substituted"]
    substitute: str | None = None
    notes: str = Field(min_length=5, max_length=1000)


class RescheduleCommand(Command):
    lesson: str
    expected_revision: int = Field(ge=1)
    teacher: str
    room: str
    school_date: date
    starts_at: time
    ends_at: time
    reason: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def valid_times(self):
        if self.starts_at >= self.ends_at:
            raise ValueError("End time must be after start time.")
        return self
