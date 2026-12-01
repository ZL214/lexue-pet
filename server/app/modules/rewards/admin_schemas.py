from typing import Any

from pydantic import Field

from app.common.schemas import RequestSchema


class RuleConfigUpdateRequest(RequestSchema):
    config_value: Any
    description: str | None = Field(default=None, max_length=255)
