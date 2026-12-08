from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command, Input


class RecordQuery(Input):
    campus: str
    kind: Literal["Admission", "Employee"]
    record: str = Field(min_length=1, max_length=140)


class UploadCommand(Command):
    kind: Literal["Admission", "Employee"]
    record: str = Field(min_length=1, max_length=140)
    category: str = Field(min_length=2, max_length=80)
    image_base64: str = Field(min_length=1, max_length=7_000_000)
    reason: str = Field(min_length=5, max_length=500)


class RetireCommand(Command):
    document: str
    reason: str = Field(min_length=5, max_length=500)
