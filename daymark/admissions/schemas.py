from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class GuardianCommand(Command):
    guardian_name: str = Field(min_length=2, max_length=120)
    email: str = Field(default="", max_length=140)
    mobile: str = Field(default="", max_length=30)


class DocumentStatus(Input):
    label: str = Field(min_length=2, max_length=80)
    state: Literal["Pending", "Received", "Not required"]


class ApplicationCommand(Command):
    school_class: str
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(default="", max_length=80)
    date_of_birth: date
    application_date: date
    joining_date: date
    kind: Literal["New", "Existing"] = "New"
    guardian: str | None = None
    relation: Literal["Mother", "Father", "Others"] = "Others"
    b_form_status: Literal["Pending", "Received", "Not required"] = "Pending"
    documents: list[DocumentStatus] = Field(default_factory=list, max_length=15)
    source_id: str = Field(default="", max_length=100)

    @model_validator(mode="after")
    def valid_dates(self):
        if self.date_of_birth >= min(self.application_date, self.joining_date):
            raise ValueError("Birth date must precede application and enrollment.")
        return self


class DecisionCommand(Command):
    application: str
    decision: Literal["Approve", "Reject"]
    expected_revision: int = Field(ge=1)
    reason: str = Field(default="", max_length=500)
    discount_kind: Literal["Manual", "Sibling", "Staff"] = "Manual"
    discount_percent: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    discount_reason: str = Field(default="", max_length=500)
    sibling: str | None = None
    staff_parent: str | None = None


class PolicyCommand(Command):
    effective_from: date
    expected_version: int = Field(ge=0)
    fee_plan_mode: Literal["Manual review", "Automatic class policy"]
    required_documents: list[str] = Field(default_factory=list, max_length=15)
    reason: str = Field(min_length=10, max_length=500)

    @model_validator(mode="after")
    def labels(self):
        self.required_documents = [v.strip() for v in self.required_documents]
        keys = [v.casefold() for v in self.required_documents]
        if any(len(v) < 2 or len(v) > 80 for v in self.required_documents) or len(keys) != len(
            set(keys)
        ):
            raise ValueError("Use distinct document categories, each between 2 and 80 characters.")
        if "b-form" in keys:
            raise ValueError(
                "B-Form uses the seven-day follow-up exception and cannot block admission."
            )
        return self


class FollowupCommand(Command):
    followup: str
    notes: str = Field(min_length=3, max_length=500)
