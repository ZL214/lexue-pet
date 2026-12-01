from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .admin_schemas import RuleConfigUpdateRequest
from .admin_service import AdminRuleConfigService

router = APIRouter(prefix="/api/v1", tags=["管理后台-规则"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]


def get_service(session: SessionDep) -> AdminRuleConfigService:
    return AdminRuleConfigService(session)


ServiceDep = Annotated[AdminRuleConfigService, Depends(get_service)]


@router.get("/admin/rule-configs", summary="管理端规则配置列表")
async def list_rule_configs(principal: AdminDep, service: ServiceDep):
    return success(await service.list_all())


@router.put("/admin/rule-configs/{config_key}", summary="管理端修改规则配置")
async def update_rule_config(
    config_key: str,
    payload: RuleConfigUpdateRequest,
    principal: AdminDep,
    service: ServiceDep,
):
    return success(
        await service.update(principal.account_id, config_key, payload)
    )
