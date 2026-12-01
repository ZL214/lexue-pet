from typing import Literal

from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class PetAdoptRequest(RequestSchema):
    name: str | None = Field(default=None, max_length=50)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class PetActionRequest(RequestSchema):
    action_type: Literal["feed", "touch", "skin"]
    pet_skin_id: int | None = None
