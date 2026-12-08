from decimal import Decimal

from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class Component(Input):
    item: str
    quantity: int = Field(ge=1, le=100)
    unit_selling_price: Decimal = Field(gt=0, le=10000000, decimal_places=2)


class PackCommand(Command):
    pack_code: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{1,39}$")
    title: str = Field(min_length=2, max_length=100)
    expected_version: int = Field(ge=0)
    components: list[Component] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def distinct(self):
        if len({r.item for r in self.components}) != len(self.components):
            raise ValueError("Include each component once with its total quantity.")
        return self
