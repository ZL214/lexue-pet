from typing import Literal

from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class QuestionPayload(RequestSchema):
    knowledge_point_id: int
    question_type: Literal["oral", "choice", "judge", "vertical", "application"]
    difficulty: int = Field(ge=1, le=5)
    stem: str = Field(min_length=1, max_length=2000)
    options: dict[str, str] | None = None
    standard_answer: str = Field(min_length=1, max_length=255)
    explanation: str = Field(min_length=1, max_length=5000)

    @field_validator("stem", "standard_answer", "explanation", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value
