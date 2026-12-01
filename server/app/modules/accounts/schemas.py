from pydantic import Field, field_validator

from app.common.schemas import RequestSchema


class WeChatLoginRequest(RequestSchema):
    code: str = Field(min_length=1, max_length=128)


class ParentModeRequest(RequestSchema):
    pin: str = Field(pattern=r"^\d{4}$")


class ParentPinSetRequest(RequestSchema):
    new_pin: str = Field(pattern=r"^\d{4}$")
    old_pin: str | None = Field(default=None, pattern=r"^\d{4}$")


class ConsentCreateRequest(RequestSchema):
    version: str = Field(min_length=1, max_length=20)


class ChildCreateRequest(RequestSchema):
    nickname: str = Field(min_length=1, max_length=50)

    @field_validator("nickname", mode="before")
    @classmethod
    def strip_nickname(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class ChildUpdateRequest(ChildCreateRequest):
    pass


class AdminLoginRequest(RequestSchema):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)
