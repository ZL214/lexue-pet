from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_parent_mode, require_student
from app.core.response import success
from app.infra.database import get_session

from .schemas import TaskTemplateUpdateRequest
from .service import PlanService

router = APIRouter(prefix="/api/v1", tags=["学习任务"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
StudentDep = Annotated[Principal, Depends(require_student)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]


def get_service(session: SessionDep) -> PlanService:
    return PlanService(session)


ServiceDep = Annotated[PlanService, Depends(get_service)]


@router.get("/parent/children/{child_id}/task-template", summary="查看任务模板")
async def get_task_template(child_id: int, principal: ParentDep, service: ServiceDep):
    return success(await service.get_template(principal.account_id, child_id))


@router.put("/parent/children/{child_id}/task-template", summary="保存任务模板")
async def put_task_template(
    child_id: int,
    payload: TaskTemplateUpdateRequest,
    principal: ParentDep,
    service: ServiceDep,
):
    data = await service.put_template(
        principal.account_id,
        child_id,
        payload.practice_count,
        payload.review_count,
        payload.knowledge_point_ids,
    )
    return success(data)


@router.post("/parent/children/{child_id}/tasks/today/rebuild", summary="重配今日任务")
async def rebuild_today(child_id: int, principal: ParentDep, service: ServiceDep):
    return success(await service.rebuild_today(principal.account_id, child_id))


@router.post("/children/{child_id}/tasks/today/open", summary="生成或获取今日任务")
async def open_today(child_id: int, principal: StudentDep, service: ServiceDep):
    data, created = await service.open_today(principal.account_id, child_id)
    return success(data, status_code=201 if created else 200)


@router.get("/children/{child_id}/tasks/today", summary="查看今日任务")
async def get_today(child_id: int, principal: StudentDep, service: ServiceDep):
    return success(await service.get_today(principal.account_id, child_id))
