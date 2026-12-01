from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_student
from app.core.response import success
from app.infra.database import get_session

from .schemas import PetActionRequest, PetAdoptRequest
from .service import PetService

router = APIRouter(prefix="/api/v1", tags=["宠物与徽章"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
StudentDep = Annotated[Principal, Depends(require_student)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_service(session: SessionDep) -> PetService:
    return PetService(session)


ServiceDep = Annotated[PetService, Depends(get_service)]


@router.post("/children/{child_id}/pet", status_code=201, summary="领养宠物")
async def adopt_pet(
    child_id: int,
    payload: PetAdoptRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    data = await service.adopt(principal.account_id, child_id, payload.name)
    return success(data, status_code=201)


@router.get("/children/{child_id}/pet", summary="查看宠物")
async def get_pet(child_id: int, principal: StudentDep, service: ServiceDep):
    return success(await service.get_pet(principal.account_id, child_id))


@router.get("/children/{child_id}/pet/skins", summary="宠物外观列表")
async def list_pet_skins(child_id: int, principal: StudentDep, service: ServiceDep):
    return success(await service.list_skins(principal.account_id, child_id))


@router.post("/children/{child_id}/pet/actions", summary="宠物互动")
async def pet_action(
    child_id: int,
    payload: PetActionRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.act(
            principal.account_id,
            child_id,
            payload.action_type,
            payload.pet_skin_id,
        )
    )


@router.get("/children/{child_id}/badges", summary="徽章列表")
async def list_badges(
    child_id: int,
    principal: StudentDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_badges(principal.account_id, child_id, page, page_size)
    )


@router.post("/children/{child_id}/badges/{badge_id}/claim", summary="领取徽章")
async def claim_badge(
    child_id: int,
    badge_id: int,
    idempotency_key: IdempotencyKey,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.claim_badge(
            principal.account_id,
            child_id,
            badge_id,
            idempotency_key,
        )
    )
