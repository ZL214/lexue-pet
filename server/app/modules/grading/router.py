from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_student
from app.core.response import success
from app.infra.database import get_session

from .schemas import AnswerSubmitRequest
from .service import GradingService

router = APIRouter(prefix="/api/v1", tags=["作答与判分"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
StudentDep = Annotated[Principal, Depends(require_student)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_service(session: SessionDep) -> GradingService:
    return GradingService(session)


ServiceDep = Annotated[GradingService, Depends(get_service)]


@router.post(
    "/children/{child_id}/task-items/{task_item_id}/answers",
    summary="提交作答并判分",
)
async def submit_answer(
    child_id: int,
    task_item_id: int,
    payload: AnswerSubmitRequest,
    idempotency_key: IdempotencyKey,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.submit_answer(
            principal.account_id,
            child_id,
            task_item_id,
            payload.answer_text,
            idempotency_key,
        )
    )
