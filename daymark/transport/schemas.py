from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class Stop(Input):
    code: str = Field(min_length=1, max_length=30, pattern=r"^[A-Z0-9_-]+$")
    title: str = Field(min_length=2, max_length=100)
    pickup_time: str = Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class RouteCommand(Command):
    route_code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Z0-9_-]+$")
    title: str = Field(min_length=2, max_length=100)
    stops: list[Stop] = Field(min_length=1, max_length=50)


class ServiceCommand(Command):
    route: str
    vehicle: str
    from_date: date
    to_date: date
    reason: str = Field(min_length=5, max_length=500)


class FareCommand(Command):
    route: str
    stop_code: str
    rider_kind: Literal["Student", "Employee"]
    amount: Decimal = Field(gt=0, le=1000000, decimal_places=2)
    effective_from: date
    proration: Literal["Calendar Days", "Service Days"]
    billable_months: list[int] = Field(min_length=1, max_length=12)
    due_day: int = Field(ge=1, le=28)
    policy_reference: str = Field(min_length=10, max_length=1000)

    @model_validator(mode="after")
    def months(self):
        if len(set(self.billable_months)) != len(self.billable_months) or any(
            m not in range(1, 13) for m in self.billable_months
        ):
            raise ValueError("Choose distinct billable months from 1 to 12.")
        return self


class ReplaceServiceCommand(Command):
    service: str
    expected_revision: int = Field(ge=1)
    vehicle: str
    effective_from: date
    reason: str = Field(min_length=5, max_length=500)


class FareReview(Command):
    fare: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)


class RiderCommand(Command):
    route: str
    stop_code: str
    rider_kind: Literal["Student", "Employee"]
    student: str | None = None
    employee: str | None = None
    from_date: date
    to_date: date
    reason: str = Field(min_length=5, max_length=500)

    @model_validator(mode="after")
    def rider(self):
        if (self.rider_kind == "Student" and (not self.student or self.employee)) or (
            self.rider_kind == "Employee" and (not self.employee or self.student)
        ):
            raise ValueError("Choose exactly one rider matching the rider type.")
        return self


class EndCommand(Command):
    kind: Literal["Rider", "Service"]
    record: str
    expected_revision: int = Field(ge=1)
    ends_on: date
    reason: str = Field(min_length=5, max_length=500)


class SettingsCommand(Command):
    income_account: str


class BillCommand(Command):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    preview_fingerprint: str = Field(min_length=64, max_length=64)


class ReverseBill(Command):
    bill: str
    reason: str = Field(min_length=5, max_length=500)
