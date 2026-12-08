from pydantic import Field

from daymark.core.schemas import Command


class RetryCommand(Command):
    event: str
    reason: str = Field(min_length=5, max_length=500)
