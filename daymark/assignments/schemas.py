from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class Criterion(Input):
    label: str = Field(min_length=2, max_length=100)
    max_points: int = Field(ge=1, le=100)


class HomeworkCommand(Command):
    course_link: str
    lesson: str
    title: str = Field(min_length=2, max_length=120)
    instructions: str = Field(min_length=5, max_length=20000)
    image_base64: str | None = Field(default=None, max_length=7000000)
    due_at: datetime
    late_policy: Literal["Reject", "Allow"]
    max_versions: int = Field(ge=1, le=10)
    pass_percent: Decimal = Field(ge=0, le=100, decimal_places=2)
    rubric: list[Criterion] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def policy(self):
        if self.due_at.tzinfo is not None:
            raise ValueError("Enter the due date in the campus time zone without an offset.")
        labels = [r.label.strip().casefold() for r in self.rubric]
        if len(labels) != len(set(labels)):
            raise ValueError("Rubric criteria must have distinct labels.")
        return self


class PublishCommand(Command):
    homework: str
    expected_revision: int = Field(ge=1)


class SubmissionCommand(Command):
    homework: str
    expected_revision: int = Field(ge=0)
    answer: str = Field(default="", max_length=20000)
    image_base64: str | None = Field(default=None, max_length=7000000)


class GradeCommand(Command):
    homework: str
    submission: str
    expected_revision: int = Field(ge=1)
    marks: list[Decimal] = Field(min_length=1, max_length=12)
    feedback: str = Field(min_length=3, max_length=10000)
