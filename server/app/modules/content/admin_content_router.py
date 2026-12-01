from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .admin_content_schemas import (
    KnowledgePointCreateRequest,
    KnowledgePointUpdateRequest,
    MaterialCreateRequest,
    MaterialTransitionRequest,
    MaterialUpdateRequest,
)
from .admin_content_service import AdminContentService

router = APIRouter(prefix="/api/v1", tags=["管理后台-内容"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]


def get_service(session: SessionDep) -> AdminContentService:
    return AdminContentService(session)


ServiceDep = Annotated[AdminContentService, Depends(get_service)]


@router.get("/admin/knowledge-points", summary="管理端知识点列表")
async def list_knowledge_points(
    principal: AdminDep,
    service: ServiceDep,
    status: str | None = Query(None, pattern="^(active|disabled)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_knowledge_points(status, page, page_size))


@router.post("/admin/knowledge-points", status_code=201, summary="管理端新增知识点")
async def create_knowledge_point(
    payload: KnowledgePointCreateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.create_knowledge_point(principal.account_id, payload),
        status_code=201,
    )


@router.patch("/admin/knowledge-points/{point_id}", summary="管理端修改知识点")
async def update_knowledge_point(
    point_id: int,
    payload: KnowledgePointUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update_knowledge_point(principal.account_id, point_id, payload)
    )


@router.get("/admin/knowledge-materials", summary="管理端学习资料列表")
async def list_materials(
    principal: AdminDep,
    service: ServiceDep,
    knowledge_point_id: int | None = Query(None),
    status: str | None = Query(
        None, pattern="^(draft|pending|approved|disabled)$"
    ),
    index_status: str | None = Query(None, pattern="^(pending|indexed|failed)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_materials(
            knowledge_point_id, status, index_status, page, page_size
        )
    )


@router.get("/admin/knowledge-materials/{material_id}", summary="管理端学习资料详情")
async def get_material(material_id: int, principal: AdminDep, service: ServiceDep):
    return success(await service.get_material(material_id))


@router.post(
    "/admin/knowledge-materials", status_code=201, summary="管理端新增学习资料"
)
async def create_material(
    payload: MaterialCreateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.create_material(principal.account_id, payload),
        status_code=201,
    )


@router.patch(
    "/admin/knowledge-materials/{material_id}", summary="管理端修改学习资料"
)
async def update_material(
    material_id: int,
    payload: MaterialUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update_material(principal.account_id, material_id, payload)
    )


@router.post(
    "/admin/knowledge-materials/{material_id}/transitions",
    summary="管理端学习资料审核/上下架",
)
async def transition_material(
    material_id: int,
    payload: MaterialTransitionRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.transition_material(
            principal.account_id, material_id, payload.to_status
        )
    )


@router.post(
    "/admin/knowledge-materials/{material_id}/reindex",
    status_code=202,
    summary="管理端重建学习资料索引",
)
async def reindex_material(
    material_id: int,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.reindex_material(principal.account_id, material_id),
        status_code=202,
    )
