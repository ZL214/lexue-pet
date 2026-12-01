from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_parent_mode
from app.core.response import success
from app.infra.database import get_session

from .service import TutoringService

router = APIRouter(prefix="/api/v1", tags=["家长-辅导摘要"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]


def get_service(session: SessionDep) -> TutoringService:
    return TutoringService(session)


ServiceDep = Annotated[TutoringService, Depends(get_service)]


@router.get(
    "/parent/children/{child_id}/tutoring-sessions",
    summary="家长查看辅导摘要列表",
)
async def list_tutoring_sessions(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_parent_summaries(
            principal.account_id, child_id, page, page_size
        )
    )


@router.get(
    "/parent/children/{child_id}/tutoring-sessions/{session_id}/summary",
    summary="家长查看单次辅导摘要",
)
async def get_tutoring_summary(
    child_id: int,
    session_id: int,
    principal: ParentDep,
    service: ServiceDep,
):
    return success(
        await service.get_parent_summary(principal.account_id, child_id, session_id)
    )
