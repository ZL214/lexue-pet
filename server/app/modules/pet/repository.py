from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import BadgeDef, ChildBadge, Pet, PetActionLog, PetSkin, PetStageAsset


class PetSkinRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_active(self, offset: int, limit: int) -> list[PetSkin]:
        result = await self.session.scalars(
            select(PetSkin)
            .where(PetSkin.status == "active")
            .order_by(PetSkin.sort_order.asc(), PetSkin.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def get_by_id(self, skin_id: int) -> PetSkin | None:
        return await self.session.scalar(select(PetSkin).where(PetSkin.id == skin_id))


class PetRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_child(self, child_id: int) -> Pet | None:
        return await self.session.scalar(select(Pet).where(Pet.child_id == child_id))

    def add(self, pet: Pet) -> None:
        self.session.add(pet)


class PetStageAssetRepository:
    """阶段形象素材：全部阶段一次读出，调用方按 stage 取用。"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_all(self) -> list[PetStageAsset]:
        result = await self.session.scalars(
            select(PetStageAsset).order_by(PetStageAsset.stage.asc())
        )
        return list(result.all())

    async def get_by_stage(self, stage: int) -> PetStageAsset | None:
        return await self.session.scalar(
            select(PetStageAsset).where(PetStageAsset.stage == stage)
        )

    def add(self, asset: PetStageAsset) -> None:
        self.session.add(asset)


class PetActionLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def add(self, log: PetActionLog) -> None:
        self.session.add(log)


class BadgeDefRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_active(self, offset: int, limit: int) -> list[BadgeDef]:
        result = await self.session.scalars(
            select(BadgeDef)
            .where(BadgeDef.status == "active")
            .order_by(BadgeDef.sort_order.asc(), BadgeDef.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_active(self) -> int:
        count = await self.session.scalar(
            select(func.count()).select_from(BadgeDef).where(BadgeDef.status == "active")
        )
        return int(count or 0)

    async def get_by_id(self, badge_id: int) -> BadgeDef | None:
        return await self.session.scalar(select(BadgeDef).where(BadgeDef.id == badge_id))


class ChildBadgeRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, child_id: int, badge_id: int) -> ChildBadge | None:
        return await self.session.scalar(
            select(ChildBadge).where(
                ChildBadge.child_id == child_id,
                ChildBadge.badge_id == badge_id,
            )
        )

    async def list_by_child(self, child_id: int) -> list[ChildBadge]:
        result = await self.session.scalars(
            select(ChildBadge).where(ChildBadge.child_id == child_id)
        )
        return list(result.all())

    async def count_claimed(self, child_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(ChildBadge)
            .where(ChildBadge.child_id == child_id, ChildBadge.status == "claimed")
        )
        return int(count or 0)

    def add(self, child_badge: ChildBadge) -> None:
        self.session.add(child_badge)
