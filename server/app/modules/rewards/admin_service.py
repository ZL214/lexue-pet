from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.core.exceptions import BadRequestError, NotFoundError

from .config_service import RuleConfigService
from .models import RuleConfig


class AdminRuleConfigService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self) -> dict:
        rows = list(
            (
                await self.session.scalars(
                    select(RuleConfig).order_by(
                        RuleConfig.config_group.asc(), RuleConfig.config_key.asc()
                    )
                )
            ).all()
        )
        return {
            "items": [
                {
                    "config_group": row.config_group,
                    "config_key": row.config_key,
                    "config_value": row.config_value,
                    "description": row.description,
                    "updated_at": row.updated_at,
                }
                for row in rows
            ]
        }

    async def update(
        self, admin_id: int, config_key: str, payload
    ) -> dict:
        if payload.config_value is None:
            raise BadRequestError("config_value 不能为空")

        row = await self.session.scalar(
            select(RuleConfig).where(RuleConfig.config_key == config_key)
        )
        if row is None:
            raise NotFoundError("规则配置不存在")

        row.config_value = payload.config_value
        if payload.description is not None:
            row.description = payload.description
        row.updated_by_admin_id = admin_id
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="rule_config_update",
            target_type="rule_config",
            target_id=row.id,
            detail={"config_key": row.config_key},
        )
        await self.session.commit()
        RuleConfigService.invalidate()
        await self.session.refresh(row)
        return {
            "config_key": row.config_key,
            "config_value": row.config_value,
            "description": row.description,
            "updated_at": row.updated_at,
        }
