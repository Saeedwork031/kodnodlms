from datetime import date, time
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class GradeBand(Input):
    grade: str = Field(min_length=1, max_length=8)
    threshold: int = Field(ge=0, le=100)


class GradePolicyCommand(Command):
    title: str = Field(min_length=2, max_length=100)
    effective_from: date
    effective_to: date
    absent_handling: Literal["Zero", "Defer"]
    bands: list[GradeBand] = Field(min_length=2, max_length=12)
    promotion_grades: list[str] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def valid_scale(self):
        if self.effective_to < self.effective_from:
            raise ValueError("Policy dates are invalid.")
        thresholds = [r.threshold for r in self.bands]
        labels = [r.grade.casefold() for r in self.bands]
        if len(set(self.promotion_grades)) != len(self.promotion_grades) or any(
            g not in {r.grade for r in self.bands} for g in self.promotion_grades
        ):
            raise ValueError("Promotion grades must be distinct grades from this policy.")
        if (
            0 not in thresholds
            or len(set(thresholds)) != len(thresholds)
            or len(set(labels)) != len(labels)
        ):
            raise ValueError(
                "Grades and thresholds must be distinct, including a grade starting at zero."
            )
        return self


class Criterion(Input):
    label: str = Field(min_length=2, max_length=100)
    maximum: int = Field(ge=1, le=1000)


class ExamCommand(Command):
    school_class: str
    course: str
    room: str
    teacher: str
    policy: str
    title: str = Field(min_length=2, max_length=120)
    exam_date: date
    starts_at: time
    ends_at: time
    criteria: list[Criterion] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def valid_exam(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("The exam must finish after it starts.")
        names = [r.label.strip().casefold() for r in self.criteria]
        if len(set(names)) != len(names):
            raise ValueError("Exam criteria must be distinct.")
        return self


class StudentMark(Input):
    student: str
    marks: list[Decimal] = Field(min_length=1, max_length=10)
    comment: str = Field(default="", max_length=500)


class MarkCommand(Command):
    exam: str
    expected_revision: int = Field(ge=1)
    rows: list[StudentMark] = Field(min_length=1, max_length=200)
    override_reason: str = Field(default="", max_length=500)


class MappingCommand(Command):
    exam: str
    expected_revision: int = Field(ge=1)
    criterion_index: int = Field(ge=0, le=9)
    source_type: Literal["Homework", "Quiz"]
    source_name: str = Field(min_length=1, max_length=140)


class ImportMarksCommand(Command):
    exam: str
    expected_revision: int = Field(ge=1)
    mapping: str = Field(min_length=1, max_length=140)
    students: list[str] = Field(min_length=1, max_length=200)


class ReviewCommand(Command):
    exam: str
    expected_revision: int = Field(ge=1)
    action: Literal["Request review", "Release", "Return", "Reopen"]
    reason: str = Field(default="", max_length=500)
