from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import (
    Principal,
    require_admin,
    require_family,
    require_parent_mode,
    require_student,
)
from app.core.response import success
from app.infra.database import get_session

from .schemas import (
    AdminLoginRequest,
    ChildCreateRequest,
    ChildUpdateRequest,
    ConsentCreateRequest,
    ParentModeRequest,
    ParentPinSetRequest,
    WeChatLoginRequest,
)
from .service import AccountService

router = APIRouter(prefix="/api/v1", tags=["认证与账户"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_service(session: SessionDep) -> AccountService:
    return AccountService(session)


ServiceDep = Annotated[AccountService, Depends(get_service)]
StudentDep = Annotated[Principal, Depends(require_student)]
ParentDep = Annotated[Principal, Depends(require_parent_mode)]
FamilyDep = Annotated[Principal, Depends(require_family)]
AdminDep = Annotated[Principal, Depends(require_admin)]


@router.post("/auth/wechat/login", summary="微信登录（支持模拟登录开关）")
async def wechat_login(payload: WeChatLoginRequest, service: ServiceDep):
    return success(await service.wechat_login(payload.code))


@router.post("/auth/parent-mode", summary="验证 PIN 进入家长模式")
async def enter_parent_mode(
    payload: ParentModeRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(await service.enter_parent_mode(principal.account_id, payload.pin))


@router.post("/auth/parent-pin", summary="设置或修改家长 PIN")
async def set_parent_pin(
    payload: ParentPinSetRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.set_parent_pin(
            principal.account_id, payload.new_pin, payload.old_pin
        )
    )


@router.get("/auth/me", summary="恢复学生模式登录态")
async def me(principal: StudentDep, service: ServiceDep):
    return success(await service.me(principal.account_id))


@router.post("/admin/auth/login", summary="管理员登录")
async def admin_login(payload: AdminLoginRequest, service: ServiceDep):
    return success(await service.admin_login(payload.username, payload.password))


@router.get("/admin/auth/me", summary="管理员登录态")
async def admin_me(principal: AdminDep, service: ServiceDep):
    return success(await service.admin_me(principal.account_id))


@router.get("/consents/current", summary="当前同意书状态")
async def consent_status(principal: StudentDep, service: ServiceDep):
    return success(await service.consent_status(principal.account_id))


@router.post("/consents", status_code=201, summary="记录监护人同意")
async def record_consent(payload: ConsentCreateRequest, principal: StudentDep, service: ServiceDep):
    data = await service.record_consent(principal.account_id, payload.version)
    return success(data, status_code=201)


@router.get("/children", summary="孩子列表")
async def list_children(
    principal: StudentDep,
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list_children(principal.account_id, page, page_size))


@router.post("/children", status_code=201, summary="创建孩子档案")
async def create_child(payload: ChildCreateRequest, principal: StudentDep, service: ServiceDep):
    data = await service.create_child(principal.account_id, payload.nickname)
    return success(data, status_code=201)


@router.get("/children/{child_id}", summary="孩子详情")
async def get_child(child_id: int, principal: FamilyDep, service: ServiceDep):
    return success(await service.get_child(principal.account_id, child_id))


@router.patch("/parent/children/{child_id}", summary="修改孩子昵称（家长模式）")
async def update_child(
    child_id: int,
    payload: ChildUpdateRequest,
    principal: ParentDep,
    service: ServiceDep,
):
    return success(await service.update_child(principal.account_id, child_id, payload.nickname))
