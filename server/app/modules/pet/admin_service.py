from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError

from .models import BadgeDef, PetSkin, PetStageAsset
from .repository import PetStageAssetRepository

_ALLOWED_CONDITION_TYPES = {"task_completed_count", "pet_stage"}
_ALLOWED_OPERATORS = {">=", ">", "=="}
# 成长阶段是固定的三档（与 pet/service.py 的 STAGE_KEYS 一致），管理端必须三行都能看到
_PET_STAGES = (1, 2, 3)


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
        self.stage_assets = PetStageAssetRepository(session)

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

    # ---------- 阶段形象素材 ----------
    async def list_stage_assets(self) -> dict:
        """固定返回 1/2/3 三档：库里缺哪档就补空字符串，避免前端按固定三行渲染时取不到键。"""
        stored = {
            row.stage: row.asset_path or ""
            for row in await self.stage_assets.list_all()
        }
        return {
            "items": [
                {"stage": stage, "asset_path": stored.get(stage, "")}
                for stage in _PET_STAGES
            ]
        }

    async def update_stage_asset(self, admin_id: int, stage: int, payload) -> dict:
        asset = await self.stage_assets.get_by_stage(stage)
        if asset is None:
            # 契约是「PUT 即配置该阶段」，迁移后的库缺行时补建，保证写入一定能落地
            asset = PetStageAsset(stage=stage, asset_path=payload.asset_path)
            self.stage_assets.add(asset)
        else:
            asset.asset_path = payload.asset_path
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="pet_stage_asset_update",
            target_type="pet_stage_asset",
            # 阶段素材以 stage 唯一，审计按 stage 定位比自增 id 更直观
            target_id=stage,
            detail={"asset_path": payload.asset_path},
        )
        await self.session.commit()
        return {"stage": asset.stage, "asset_path": asset.asset_path}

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
