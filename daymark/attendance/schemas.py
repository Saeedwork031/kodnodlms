from datetime import date
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command, Input

Status = Literal["Present", "Late", "Absent-excused", "Absent-unexcused"]
Kind = Literal["Daily", "Period", "Exam"]


class Entry(Input):
    student: str = Field(min_length=1, max_length=140)
    attendance: Status


class RegisterCommand(Command):
    school_class: str = Field(min_length=1, max_length=140)
    school_date: date
    register_kind: Kind = "Daily"
    slot: str = Field(default="daily", min_length=1, max_length=100)
    course_schedule: str | None = None
    expected_revision: int = Field(default=0, ge=0)
    correction_reason: str | None = Field(default=None, max_length=500)
    entries: list[Entry] = Field(min_length=1, max_length=200)


class AttendancePolicyCommand(Command):
    effective_from: date
    late_credit: Literal["Full", "None"]
    excused_denominator: Literal["Include", "Exclude"]
    reason: str = Field(min_length=5, max_length=500)
