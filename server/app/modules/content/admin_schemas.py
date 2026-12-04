from typing import Literal

from pydantic import Field, field_validator

from app.common.schemas import RequestSchema
from app.modules.content.question_schemas import QuestionPayload


class AdminQuestionCreate(QuestionPayload):
    publish: bool = False


class AdminQuestionUpdate(RequestSchema):
    difficulty: int | None = Field(default=None, ge=1, le=5)
    stem: str | None = Field(default=None, min_length=1, max_length=2000)
    options: dict[str, str] | None = None
    standard_answer: str | None = Field(default=None, min_length=1, max_length=255)
    explanation: str | None = Field(default=None, min_length=1, max_length=5000)
    tutoring_only: bool | None = None

    @field_validator("stem", "standard_answer", "explanation", mode="before")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class AdminQuestionTransition(RequestSchema):
    to_status: Literal["draft", "pending", "approved", "offline", "rejected"]
    review_note: str | None = Field(default=None, max_length=255)

    @field_validator("review_note", mode="before")
    @classmethod
    def strip_note(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class AdminQuestionDraftRequest(RequestSchema):
    """AI 出题请求：只生成草稿，审核后再入库。"""

    knowledge_point_id: int
    question_type: Literal["oral", "choice", "judge", "vertical", "application"]
    difficulty: int = Field(ge=1, le=5)
