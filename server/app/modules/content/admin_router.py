from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .admin_schemas import (
    AdminQuestionCreate,
    AdminQuestionDraftRequest,
    AdminQuestionTransition,
    AdminQuestionUpdate,
)
from .admin_service import AdminQuestionService

router = APIRouter(prefix="/api/v1", tags=["管理后台-题库"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]


def get_service(session: SessionDep) -> AdminQuestionService:
    return AdminQuestionService(session)


ServiceDep = Annotated[AdminQuestionService, Depends(get_service)]


@router.post(
    "/admin/questions/draft",
    summary="AI 生成题目草稿（审核后入库）",
)
async def draft_question(
    payload: AdminQuestionDraftRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(await service.draft(principal.account_id, payload))


@router.get("/admin/questions", summary="管理端题目列表")
async def list_questions(
    principal: AdminDep,
    service: ServiceDep,
    status: str | None = Query(
        None, pattern="^(draft|pending|approved|offline|rejected|withdrawn)$"
    ),
    source: str | None = Query(None, pattern="^(admin|parent|generated)$"),
    knowledge_point_id: int | None = Query(None),
    question_type: str | None = Query(
        None, pattern="^(oral|choice|judge|vertical|application)$"
    ),
    keyword: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_questions(
            status=status,
            source=source,
            knowledge_point_id=knowledge_point_id,
            question_type=question_type,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/admin/questions/{question_id}", summary="管理端题目详情")
async def get_question(question_id: int, principal: AdminDep, service: ServiceDep):
    return success(await service.detail(question_id))


@router.post("/admin/questions", status_code=201, summary="管理员新增题目")
async def create_question(
    payload: AdminQuestionCreate,
    principal: AdminDep,
    service: ServiceDep,
):
    data = await service.create(principal.account_id, payload)
    return success(data, status_code=201)


@router.patch("/admin/questions/{question_id}", summary="管理员编辑题目")
async def update_question(
    question_id: int,
    payload: AdminQuestionUpdate,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update(principal.account_id, question_id, payload)
    )


@router.post(
    "/admin/questions/{question_id}/transitions",
    summary="管理员审核/上下架题目",
)
async def transition_question(
    question_id: int,
    payload: AdminQuestionTransition,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.transition(
            principal.account_id,
            question_id,
            payload.to_status,
            payload.review_note,
        )
    )
