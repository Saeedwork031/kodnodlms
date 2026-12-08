from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Command(Input):
    campus: str = Field(min_length=1, max_length=140)
    idempotency_key: str = Field(min_length=8, max_length=128)
