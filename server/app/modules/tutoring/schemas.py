from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class SessionConfirmRequest(RequestSchema):
    confirmed_text: str = Field(min_length=1, max_length=2000)

    @field_validator("confirmed_text", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class TranscriptConfirmRequest(RequestSchema):
    transcript_text: str = Field(min_length=1, max_length=1000)
    confirmed: bool

    @field_validator("transcript_text", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class TutorReplyRequest(RequestSchema):
    source_turn_id: int = Field(ge=1)
