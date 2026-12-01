from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError

from .models import BadgeDef, PetSkin

_ALLOWED_CONDITION_TYPES = {"task_completed_count", "pet_stage"}
_ALLOWED_OPERATORS = {">=", ">", "=="}


def _validate_condition(condition: dict) -> dict:
    condition_type = condition.get("type")
    operator = condition.get("operator", ">=")
    value = condition.get("value")
    if condition_type not in _ALLOWED_CONDITION_TYPES:
        raise BadRequestError("徽章条件 type 不支持")
    if operator not in _ALLOWED_OPERATORS:
        raise BadRequestError("徽章条件 operator 不支持")
    if not isinstance(value, (int, float)) or value < 0:
        raise BadRequestError("徽章条件 value 必须是非负数")
    return {"type": condition_type, "operator": operator, "value": value}


class AdminPetService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # ---------- 徽章 ----------
    async def list_badges(
        self, status: str | None, page: int, page_size: int
    ) -> dict:
        stmt = select(BadgeDef)
        if status:
            stmt = stmt.where(BadgeDef.status == status)
        total = int(
            (
                await self.session.scalar(
                    select(func.count()).select_from(stmt.subquery())
                )
            )
            or 0
        )
        rows = list(
            (
                await self.session.scalars(
                    stmt.order_by(BadgeDef.sort_order.asc(), BadgeDef.id.asc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [self._badge_dict(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def create_badge(self, admin_id: int, payload) -> dict:
        existing = await self.session.scalar(
            select(BadgeDef).where(BadgeDef.code == payload.code)
        )
        if existing is not None:
            raise ConflictError("徽章编码已存在")
        condition = _validate_condition(payload.condition)
        badge = BadgeDef(
            code=payload.code,
            name=payload.name,
            description=payload.description,
            condition_json=condition,
            reward_points=payload.reward_points,
            icon_path=payload.icon_path,
            status="active",
            sort_order=payload.sort_order,
        )
        self.session.add(badge)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="badge_create",
            target_type="badge_def",
            target_id=badge.id,
            detail={"code": badge.code},
        )
        await self.session.commit()
        return self._badge_dict(badge)

    async def update_badge(self, admin_id: int, badge_id: int, payload) -> dict:
        badge = await self.session.scalar(
            select(BadgeDef).where(BadgeDef.id == badge_id)
        )
        if badge is None:
            raise NotFoundError("徽章不存在")
        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise BadRequestError("至少提供一个要修改的字段")
        if "condition" in data:
            badge.condition_json = _validate_condition(data.pop("condition"))
        for key, value in data.items():
            setattr(badge, key, value)
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="badge_update",
            target_type="badge_def",
            target_id=badge.id,
            detail={"fields": sorted(data)},
        )
        await self.session.commit()
        return self._badge_dict(badge)

    # ---------- 宠物外观 ----------
    async def list_skins(
        self, status: str | None, page: int, page_size: int
    ) -> dict:
        stmt = select(PetSkin)
        if status:
            stmt = stmt.where(PetSkin.status == status)
        total = int(
            (
                await self.session.scalar(
                    select(func.count()).select_from(stmt.subquery())
                )
            )
            or 0
        )
        rows = list(
            (
                await self.session.scalars(
                    stmt.order_by(PetSkin.sort_order.asc(), PetSkin.id.asc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [
                {
                    "id": str(row.id),
                    "code": row.code,
                    "name": row.name,
                    "asset_path": row.asset_path,
                    "status": row.status,
                    "sort_order": row.sort_order,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def create_skin(self, admin_id: int, payload) -> dict:
        existing = await self.session.scalar(
            select(PetSkin).where(PetSkin.code == payload.code)
        )
        if existing is not None:
            raise ConflictError("外观编码已存在")
        skin = PetSkin(
            code=payload.code,
            name=payload.name,
            asset_path=payload.asset_path,
            status="active",
            sort_order=payload.sort_order,
        )
        self.session.add(skin)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="pet_skin_create",
            target_type="pet_skin",
            target_id=skin.id,
            detail={"code": skin.code},
        )
        await self.session.commit()
        return {
            "id": str(skin.id),
            "code": skin.code,
            "name": skin.name,
            "asset_path": skin.asset_path,
            "status": skin.status,
            "sort_order": skin.sort_order,
        }

    async def update_skin(self, admin_id: int, skin_id: int, payload) -> dict:
        skin = await self.session.scalar(
            select(PetSkin).where(PetSkin.id == skin_id)
        )
        if skin is None:
            raise NotFoundError("宠物外观不存在")
        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise BadRequestError("至少提供一个要修改的字段")
        for key, value in data.items():
            setattr(skin, key, value)
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="pet_skin_update",
            target_type="pet_skin",
            target_id=skin.id,
            detail={"fields": sorted(data)},
        )
        await self.session.commit()
        return {
            "id": str(skin.id),
            "code": skin.code,
            "name": skin.name,
            "asset_path": skin.asset_path,
            "status": skin.status,
            "sort_order": skin.sort_order,
        }

    @staticmethod
    def _badge_dict(badge: BadgeDef) -> dict:
        return {
            "id": str(badge.id),
            "code": badge.code,
            "name": badge.name,
            "description": badge.description,
            "condition": badge.condition_json,
            "reward_points": badge.reward_points,
            "icon_path": badge.icon_path,
            "status": badge.status,
            "sort_order": badge.sort_order,
        }
