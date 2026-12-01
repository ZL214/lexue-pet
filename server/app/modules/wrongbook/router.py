from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_family
from app.core.response import success
from app.infra.database import get_session

from .service import WrongbookService

router = APIRouter(prefix="/api/v1", tags=["错题本"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
FamilyDep = Annotated[Principal, Depends(require_family)]


def get_service(session: SessionDep) -> WrongbookService:
    return WrongbookService(session)


ServiceDep = Annotated[WrongbookService, Depends(get_service)]


@router.get("/children/{child_id}/wrong-questions", summary="错题列表")
async def list_wrong_questions(
    child_id: int,
    principal: FamilyDep,
    service: ServiceDep,
    status: str | None = Query(None, pattern="^(learning|mastered)$"),
    knowledge_point_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_wrong_questions(
            principal.account_id,
            child_id,
            status=status,
            knowledge_point_id=knowledge_point_id,
            page=page,
            page_size=page_size,
        )
    )


@router.get(
    "/children/{child_id}/wrong-questions/{wrong_question_id}",
    summary="错题详情",
)
async def get_wrong_question(
    child_id: int,
    wrong_question_id: int,
    principal: FamilyDep,
    service: ServiceDep,
):
    return success(
        await service.get_detail(
            principal.account_id,
            child_id,
            wrong_question_id,
            include_judge_detail=principal.mode == "parent",
        )
    )
