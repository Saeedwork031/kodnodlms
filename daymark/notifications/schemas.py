from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class ReadCommand(Command):
    notification: str


class PreferenceCommand(Command):
    muted_topics: list[
        Literal[
            "attendance.saved",
            "attendance.absence",
            "payment.received",
            "homework.published",
            "transport.changed",
        ]
    ] = Field(default_factory=list, max_length=5)


class ReassignCommand(Command):
    request: str
    expected_revision: int = Field(ge=1)
    manager: str
    reason: str = Field(min_length=5, max_length=500)
