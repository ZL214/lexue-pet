from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_parent_mode
from app.core.response import success
from app.infra.database import get_session

from .schemas import ParentQuestionCreate, ParentQuestionUpdate
from .service import ParentQuestionService

router = APIRouter(prefix="/api/v1", tags=["家长自建题"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]


def get_service(session: SessionDep) -> ParentQuestionService:
    return ParentQuestionService(session)


ServiceDep = Annotated[ParentQuestionService, Depends(get_service)]


@router.post(
    "/parent/children/{child_id}/questions",
    status_code=201,
    summary="家长提交题目（待审核）",
)
async def create_question(
    child_id: int,
    payload: ParentQuestionCreate,
    principal: ParentDep,
    service: ServiceDep,
):
    data = await service.create(principal.account_id, child_id, payload)
    return success(data, status_code=201)


@router.get("/parent/children/{child_id}/questions", summary="家长查看自己提交的题目")
async def list_questions(
    child_id: int,
    principal: ParentDep,
    service: ServiceDep,
    status: str | None = Query(
        None, pattern="^(pending|approved|rejected|withdrawn)$"
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_questions(
            principal.account_id,
            child_id,
            status=status,
            page=page,
            page_size=page_size,
        )
    )


@router.patch(
    "/parent/children/{child_id}/questions/{question_id}",
    summary="家长修改待审核题目",
)
async def update_question(
    child_id: int,
    question_id: int,
    payload: ParentQuestionUpdate,
    principal: ParentDep,
    service: ServiceDep,
):
    return success(
        await service.update(
            principal.account_id, child_id, question_id, payload
        )
    )


@router.post(
    "/parent/children/{child_id}/questions/{question_id}/withdraw",
    summary="家长撤回待审核题目",
)
async def withdraw_question(
    child_id: int,
    question_id: int,
    principal: ParentDep,
    service: ServiceDep,
):
    return success(
        await service.withdraw(principal.account_id, child_id, question_id)
    )
