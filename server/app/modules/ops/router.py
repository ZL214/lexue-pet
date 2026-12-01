from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_parent_mode
from app.core.response import success
from app.infra.database import get_session

from .schemas import FeedbackCreateRequest
from .service import FeedbackService

router = APIRouter(prefix="/api/v1", tags=["家长-反馈"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]


def get_service(session: SessionDep) -> FeedbackService:
    return FeedbackService(session)


ServiceDep = Annotated[FeedbackService, Depends(get_service)]


@router.post(
    "/parent/children/{child_id}/feedback",
    status_code=201,
    summary="家长提交内容反馈",
)
async def create_feedback(
    child_id: int,
    payload: FeedbackCreateRequest,
    principal: ParentDep,
    service: ServiceDep,
):
    data = await service.create(principal.account_id, child_id, payload)
    return success(data, status_code=201)


@router.get("/parent/children/{child_id}/feedback", summary="家长查看自己的反馈")
async def list_feedback(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list(principal.account_id, child_id, page, page_size)
    )
