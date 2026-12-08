from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class ActivationCommand(Command):
    module_key: Literal[
        "fees",
        "accounting",
        "inventory",
        "purchasing",
        "sales",
        "people",
        "payroll",
        "fleet",
        "transport",
        "learning",
    ]
    enabled: bool
    expected_revision: int = Field(ge=0)
    reason: str = Field(min_length=5, max_length=500)


class GrantCommand(Command):
    operator: str
    hours: int = Field(ge=1, le=8)
    reason: str = Field(min_length=10, max_length=500)


class RevokeCommand(Command):
    grant: str
    reason: str = Field(min_length=5, max_length=500)
