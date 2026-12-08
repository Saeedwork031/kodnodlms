from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class VehicleCommand(Command):
    license_plate: str = Field(min_length=2, max_length=40, pattern=r"^[A-Z0-9 -]+$")
    make: str = Field(min_length=2, max_length=60)
    model: str = Field(min_length=1, max_length=60)
    fuel_type: Literal["Petrol", "Diesel"]
    last_odometer: int = Field(ge=0, le=99999999)
    capacity: int = Field(ge=1, le=100)
    registration_expires: date
    permit_expires: date
    insurance_start: date
    insurance_expires: date


class VehicleUpdate(Command):
    vehicle: str
    expected_revision: int = Field(ge=1)
    capacity: int = Field(ge=1, le=100)
    registration_expires: date
    permit_expires: date
    insurance_expires: date
    enabled: bool
    reason: str = Field(min_length=5, max_length=500)


class DriverCommand(Command):
    vehicle: str
    employee: str
    from_date: date
    to_date: date
    reason: str = Field(min_length=5, max_length=500)


class OutageCommand(Command):
    vehicle: str
    from_date: date
    to_date: date
    reason: str = Field(min_length=5, max_length=500)


class LogCommand(Command):
    vehicle: str
    date: date
    odometer: int = Field(ge=0, le=99999999)
    fuel_qty: Decimal = Field(ge=0, le=10000, decimal_places=3)
    fuel_price: Decimal = Field(ge=0, le=100000, decimal_places=2)
    service_cost: Decimal = Field(ge=0, le=10000000, decimal_places=2)
    bill_reference: str = Field(default="", max_length=100)
    reason: str = Field(min_length=5, max_length=500)


class CorrectionCommand(Command):
    vehicle: str
    old_reading: int = Field(ge=0)
    new_reading: int = Field(ge=0, le=99999999)
    reason: str = Field(min_length=10, max_length=500)


class CorrectionReview(Command):
    correction: str
    expected_revision: int = Field(ge=1)
    action: Literal["Approve", "Reject"]
    reason: str = Field(min_length=5, max_length=500)


class CancelCommand(Command):
    kind: Literal["Driver", "Outage"]
    record: str
    expected_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=500)
