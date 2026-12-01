from pydantic import Field

from app.common.schemas import RequestSchema


class TaskTemplateUpdateRequest(RequestSchema):
    practice_count: int = Field(ge=1, le=20)
    review_count: int = Field(ge=0, le=20)
    knowledge_point_ids: list[int] = Field(min_length=1, max_length=4)
