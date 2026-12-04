from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .admin_schemas import (
    BadgeCreateRequest,
    BadgeUpdateRequest,
    PetSkinCreateRequest,
    PetSkinUpdateRequest,
    PetStageAssetUpdateRequest,
)
from .admin_service import AdminPetService

router = APIRouter(prefix="/api/v1", tags=["管理后台-宠物规则"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]
# 成长阶段固定三档，越界交给统一的 422 VALIDATION_ERROR 处理，避免服务里再散落一套校验
StagePath = Annotated[
    int, Path(ge=1, le=3, description="成长阶段：1 幼年 / 2 成年 / 3 完全体")
]


def get_service(session: SessionDep) -> AdminPetService:
    return AdminPetService(session)


ServiceDep = Annotated[AdminPetService, Depends(get_service)]


@router.get("/admin/badges", summary="管理端徽章列表")
async def list_badges(
    principal: AdminDep,
    service: ServiceDep,
    status: str | None = Query(None, pattern="^(active|disabled)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_badges(status, page, page_size))


@router.post("/admin/badges", status_code=201, summary="管理端新增徽章")
async def create_badge(
    payload: BadgeCreateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.create_badge(principal.account_id, payload),
        status_code=201,
    )


@router.patch("/admin/badges/{badge_id}", summary="管理端修改徽章")
async def update_badge(
    badge_id: int,
    payload: BadgeUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update_badge(principal.account_id, badge_id, payload)
    )


@router.get("/admin/pet-skins", summary="管理端宠物外观列表")
async def list_skins(
    principal: AdminDep,
    service: ServiceDep,
    status: str | None = Query(None, pattern="^(active|disabled)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_skins(status, page, page_size))


@router.post("/admin/pet-skins", status_code=201, summary="管理端新增宠物外观")
async def create_skin(
    payload: PetSkinCreateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.create_skin(principal.account_id, payload),
        status_code=201,
    )


@router.patch("/admin/pet-skins/{skin_id}", summary="管理端修改宠物外观")
async def update_skin(
    skin_id: int,
    payload: PetSkinUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update_skin(principal.account_id, skin_id, payload)
    )


@router.get("/admin/pet-stage-assets", summary="管理端阶段形象素材列表")
async def list_stage_assets(principal: AdminDep, service: ServiceDep):
    return success(await service.list_stage_assets())


@router.put("/admin/pet-stage-assets/{stage}", summary="管理端修改阶段形象素材")
async def update_stage_asset(
    stage: StagePath,
    payload: PetStageAssetUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update_stage_asset(principal.account_id, stage, payload)
    )
