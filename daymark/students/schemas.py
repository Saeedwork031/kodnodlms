from datetime import date
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class Transition(Command):
    student: str
    action: Literal["Transfer", "Promote", "Leave", "Readmit"]
    effective_date: date
    current_enrollment: str | None = None
    target_campus: str | None = None
    target_class: str | None = None
    promotion_exam: str | None = None
    reason: str = Field(min_length=5, max_length=500)


class ExitRequest(Command):
    student: str
    effective_date: date
    preview_fingerprint: str = Field(min_length=64, max_length=64)
    retain_posted_dues: Literal[True]
    reason: str = Field(min_length=10, max_length=500)


class ExitReview(Command):
    request: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    retain_posted_dues: Literal[True]
    reason: str = Field(min_length=10, max_length=500)
