from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_student
from app.core.response import success
from app.infra.database import get_session

from .schemas import RewardClaimRequest
from .service import RewardsService

router = APIRouter(prefix="/api/v1", tags=["积分与奖励"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
StudentDep = Annotated[Principal, Depends(require_student)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_service(session: SessionDep) -> RewardsService:
    return RewardsService(session)


ServiceDep = Annotated[RewardsService, Depends(get_service)]


@router.post(
    "/children/{child_id}/tasks/{daily_task_id}/rewards/claim",
    summary="领取任务奖励",
)
async def claim_reward(
    child_id: int,
    daily_task_id: int,
    payload: RewardClaimRequest,
    idempotency_key: IdempotencyKey,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.claim_reward(
            principal.account_id,
            child_id,
            daily_task_id,
            payload.reward_type,
            idempotency_key,
        )
    )


@router.get("/children/{child_id}/points/ledger", summary="积分流水")
async def list_ledger(
    child_id: int,
    principal: StudentDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_ledger(principal.account_id, child_id, page, page_size)
    )


@router.get("/children/{child_id}/progress", summary="学生端进步")
async def get_progress(child_id: int, principal: StudentDep, service: ServiceDep):
    return success(await service.get_progress(principal.account_id, child_id))
