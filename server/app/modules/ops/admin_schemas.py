from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class FeedbackProcessRequest(RequestSchema):
    reply_text: str = Field(min_length=1, max_length=2000)

    @field_validator("reply_text", mode="before")
    @classmethod
    def strip_reply(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value
