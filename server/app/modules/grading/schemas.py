from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class AnswerSubmitRequest(RequestSchema):
    answer_text: str = Field(min_length=1, max_length=500)

    @field_validator("answer_text", mode="before")
    @classmethod
    def strip_answer(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value
