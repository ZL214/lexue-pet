from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RequestSchema(BaseModel):
    """请求体基类：拒绝未知字段，避免前端误传。"""

    model_config = ConfigDict(extra="forbid")


class PageResult(BaseModel, Generic[T]):
    """统一分页结构。"""

    items: list[T]
    page: int
    page_size: int
    total: int
