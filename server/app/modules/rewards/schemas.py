from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class RewardClaimRequest(RequestSchema):
    reward_type: str = Field(pattern="^(basic|extra)$")

    @field_validator("reward_type", mode="before")
    @classmethod
    def lower_reward_type(cls, value: str) -> str:
        return value.strip().lower() if isinstance(value, str) else value
