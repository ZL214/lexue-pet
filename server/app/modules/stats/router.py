from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_parent_mode
from app.core.response import success
from app.infra.database import get_session

from .service import StatsService

router = APIRouter(prefix="/api/v1", tags=["家长-统计"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]


def get_service(session: SessionDep) -> StatsService:
    return StatsService(session)


ServiceDep = Annotated[StatsService, Depends(get_service)]

WindowQuery = Query("7d", pattern="^(7d|30d|all)$")


@router.get("/parent/children/{child_id}/stats/overview", summary="家长统计概览")
async def stats_overview(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    window: str = WindowQuery,
):
    return success(await service.overview(principal.account_id, child_id, window))


@router.get(
    "/parent/children/{child_id}/stats/knowledge-points",
    summary="家长查看知识点表现",
)
async def stats_knowledge_points(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    window: str = WindowQuery,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.knowledge_points(
            principal.account_id, child_id, window, page, page_size
        )
    )


@router.get(
    "/parent/children/{child_id}/learning-summary",
    summary="家长查看学习总结",
)
async def learning_summary(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    window: str = WindowQuery,
):
    return success(
        await service.learning_summary(principal.account_id, child_id, window)
    )


@router.get("/parent/children/{child_id}/activity", summary="家长查看学习记录时间线")
async def activity(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    from_dt: datetime | None = Query(None, alias="from"),
    to_dt: datetime | None = Query(None, alias="to"),
    event_type: str | None = Query(
        None, alias="type", pattern="^(task|answer|tutoring|reward)$"
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.activity(
            principal.account_id,
            child_id,
            from_dt=from_dt,
            to_dt=to_dt,
            event_type=event_type,
            page=page,
            page_size=page_size,
        )
    )
