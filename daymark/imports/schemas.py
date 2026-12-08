from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class ExistingStudent(Input):
    external_id: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(default="", max_length=80)
    date_of_birth: date
    admission_date: date
    enrollment_date: date
    guardian_id: str = Field(default="", max_length=100)
    guardian_name: str = Field(default="", max_length=120)
    guardian_email: str = Field(default="", max_length=140)
    guardian_mobile: str = Field(default="", max_length=30)
    relation: Literal["Mother", "Father", "Others"] = "Others"
    campus: str = Field(default="", max_length=140)

    @model_validator(mode="after")
    def identity(self):
        if self.date_of_birth >= min(self.admission_date, self.enrollment_date):
            raise ValueError("Birth date must precede admission and enrollment.")
        if bool(self.guardian_id) != bool(self.guardian_name):
            raise ValueError("Guardian external ID and name must be supplied together.")
        if (self.guardian_email or self.guardian_mobile) and not self.guardian_id:
            raise ValueError("A guardian contact requires a guardian external ID and name.")
        return self


class StageCommand(Command):
    kind: Literal["Students", "Staff Attendance", "Opening Balances"] = "Students"
    school_class: str | None = None
    source_system: str = Field(min_length=2, max_length=60, pattern=r"^[A-Za-z0-9_-]+$")
    csv_text: str = Field(min_length=1, max_length=2_000_000)
    mapping: dict[str, str] = Field(default_factory=dict, max_length=13)


class StaffRow(Input):
    external_id: str = Field(min_length=1, max_length=100)
    employee: str = Field(min_length=1, max_length=140)
    attendance_date: date
    status: Literal["Present", "Absent", "Half Day"]
    reason: str = Field(min_length=5, max_length=500)
    campus: str = Field(default="", max_length=140)


class OpeningRow(Input):
    external_id: str = Field(min_length=1, max_length=100)
    student: str = Field(min_length=1, max_length=140)
    amount: Decimal = Field(gt=0, le=10000000, decimal_places=2)
    posting_date: date
    due_date: date
    source_reference: str = Field(min_length=3, max_length=100)
    reason: str = Field(min_length=5, max_length=500)
    campus: str = Field(default="", max_length=140)

    @model_validator(mode="after")
    def dates(self):
        if self.due_date < self.posting_date:
            raise ValueError("Due date cannot precede the original invoice date.")
        return self


class ReviewCommand(Command):
    batch: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Pause", "Resume", "Cancel"]
    reason: str = Field(min_length=5, max_length=500)


class PageQuery(Input):
    campus: str
    batch: str
    offset: int = Field(default=0, ge=0, le=5000)
    limit: int = Field(default=50, ge=1, le=100)
