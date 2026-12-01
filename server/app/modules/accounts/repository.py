from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AdminUser, ChildProfile, ConsentRecord, ParentAccount


class AdminUserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_username(self, username: str) -> AdminUser | None:
        return await self.session.scalar(select(AdminUser).where(AdminUser.username == username))

    async def get_by_id(self, admin_id: int) -> AdminUser | None:
        return await self.session.scalar(select(AdminUser).where(AdminUser.id == admin_id))


class ParentAccountRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_openid(self, openid: str) -> ParentAccount | None:
        return await self.session.scalar(
            select(ParentAccount).where(ParentAccount.openid == openid)
        )

    async def get_by_id(self, parent_id: int) -> ParentAccount | None:
        return await self.session.scalar(
            select(ParentAccount).where(ParentAccount.id == parent_id)
        )

    def add(self, parent: ParentAccount) -> None:
        self.session.add(parent)


class ChildProfileRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_parent(self, parent_id: int, offset: int, limit: int) -> list[ChildProfile]:
        result = await self.session.scalars(
            select(ChildProfile)
            .where(ChildProfile.parent_id == parent_id)
            .order_by(ChildProfile.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_by_parent(self, parent_id: int) -> int:
        count = await self.session.scalar(
            select(func.count()).select_from(ChildProfile).where(ChildProfile.parent_id == parent_id)
        )
        return int(count or 0)

    async def get_by_id(self, child_id: int) -> ChildProfile | None:
        return await self.session.scalar(
            select(ChildProfile).where(ChildProfile.id == child_id)
        )

    def add(self, child: ChildProfile) -> None:
        self.session.add(child)


class ConsentRecordRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, parent_id: int, version: str) -> ConsentRecord | None:
        return await self.session.scalar(
            select(ConsentRecord).where(
                ConsentRecord.parent_id == parent_id,
                ConsentRecord.consent_version == version,
            )
        )

    async def latest(self, parent_id: int) -> ConsentRecord | None:
        return await self.session.scalar(
            select(ConsentRecord)
            .where(ConsentRecord.parent_id == parent_id)
            .order_by(ConsentRecord.agreed_at.desc(), ConsentRecord.id.desc())
            .limit(1)
        )

    def add(self, record: ConsentRecord) -> None:
        self.session.add(record)
