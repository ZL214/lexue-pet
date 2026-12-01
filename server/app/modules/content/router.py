from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_family
from app.core.response import success
from app.infra.database import get_session

from .service import ContentService

router = APIRouter(prefix="/api/v1", tags=["知识点与资料"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
FamilyDep = Annotated[Principal, Depends(require_family)]


def get_service(session: SessionDep) -> ContentService:
    return ContentService(session)


ServiceDep = Annotated[ContentService, Depends(get_service)]


@router.get("/knowledge-points", summary="知识点列表")
async def list_knowledge_points(
    principal: FamilyDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_knowledge_points(page, page_size))


@router.get("/knowledge-points/{knowledge_point_id}/materials", summary="知识点学习资料")
async def list_materials(
    knowledge_point_id: int,
    principal: FamilyDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_materials(knowledge_point_id, page, page_size))
