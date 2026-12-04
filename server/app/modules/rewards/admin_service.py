from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.core.exceptions import BadRequestError, NotFoundError

from .config_service import RuleConfigService, _normalize
from .exceptions import InvalidRuleConfig
from .models import RuleConfig


# 数值型规则配置：(最小值, 最大值)
_INT_RULES: dict[str, tuple[int, int]] = {
    "pet.feed_growth_value": (0, 1000),
    "pet.feed_points_cost": (0, 10000),
    "pet.growth_stage_1_threshold": (1, 100000),
    "pet.growth_stage_2_threshold": (1, 100000),
    "pet.touch_growth_value": (0, 1000),
    "reward.base_points": (0, 10000),
    "reward.daily_points_cap": (0, 100000),
    "reward.extra_tier_a_points": (0, 10000),
    "reward.extra_tier_b_points": (0, 10000),
    "tutoring.daily_limit_value": (0, 100),
    "tutoring.max_audio_seconds": (1, 300),
    "tutoring.max_follow_up_rounds": (0, 20),
}
_FLOAT_RULES: dict[str, tuple[float, float]] = {
    "reward.extra_tier_a_threshold": (0.0, 1.0),
    "reward.extra_tier_b_threshold": (0.0, 1.0),
}
_TEXT_RULES: dict[str, set[str]] = {
    "tutoring.daily_limit_unit": {"session"},
    "pet.default_name": set(),  # 任意非空文本
}


def _validate_config_value(key: str, raw: str) -> str:
    value = (raw or "").strip()
    if not value:
        raise InvalidRuleConfig("config_value 不能为空")
    if key in _INT_RULES:
        low, high = _INT_RULES[key]
        try:
            parsed = int(value)
        except ValueError as exc:
            raise InvalidRuleConfig(f"{key} 必须是整数") from exc
        if not low <= parsed <= high:
            raise InvalidRuleConfig(f"{key} 必须在 {low}–{high} 之间")
        return str(parsed)
    if key in _FLOAT_RULES:
        low, high = _FLOAT_RULES[key]
        try:
            parsed_f = float(value)
        except ValueError as exc:
            raise InvalidRuleConfig(f"{key} 必须是数字") from exc
        if not low <= parsed_f <= high:
            raise InvalidRuleConfig(f"{key} 必须在 {low}–{high} 之间")
        return str(parsed_f)
    if key in _TEXT_RULES:
        allowed = _TEXT_RULES[key]
        if allowed and value not in allowed:
            raise InvalidRuleConfig(f"{key} 只能是 {'/'.join(sorted(allowed))}")
        if len(value) > 50:
            raise InvalidRuleConfig(f"{key} 长度不能超过 50")
        return value
    return value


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
                    "config_value": _normalize(row.config_value),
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

        row.config_value = _validate_config_value(row.config_key, payload.config_value)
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
            "config_value": _normalize(row.config_value),
            "description": row.description,
            "updated_at": row.updated_at,
        }
