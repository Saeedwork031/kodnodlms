from datetime import date

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class CampusSetup(Input):
    school_name: str = Field(min_length=2, max_length=100)
    campus_name: str = Field(min_length=2, max_length=100)
    abbreviation: str = Field(min_length=2, max_length=10, pattern=r"^[A-Z0-9-]+$")
    academic_year: str = Field(min_length=4, max_length=30)
    starts_on: date
    ends_on: date
    working_days: list[int] = Field(min_length=1, max_length=7)
    idempotency_key: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def dates_valid(self):
        if not 1 <= (self.ends_on - self.starts_on).days <= 400:
            raise ValueError("Academic session must last between 2 and 401 calendar days.")
        if any(d not in range(7) for d in self.working_days):
            raise ValueError("Choose valid weekdays.")
        return self


class ClassSetup(Command):
    class_name: str = Field(min_length=1, max_length=50)
    program: str = Field(min_length=1, max_length=50)
    capacity: int = Field(default=40, ge=1, le=200)
    academic_year: str | None = None


class SampleClass(Command):
    pass
