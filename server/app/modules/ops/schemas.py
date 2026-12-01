from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class FeedbackCreateRequest(RequestSchema):
    target_type: str = Field(pattern="^(question|tutoring|other)$")
    question_id: int | None = Field(default=None, ge=1)
    tutoring_session_id: int | None = Field(default=None, ge=1)
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content", mode="before")
    @classmethod
    def strip_content(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value
