from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Feedback


class FeedbackRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_parent_child(
        self, parent_id: int, child_id: int, offset: int, limit: int
    ) -> list[Feedback]:
        result = await self.session.scalars(
            select(Feedback)
            .where(Feedback.parent_id == parent_id, Feedback.child_id == child_id)
            .order_by(Feedback.created_at.desc(), Feedback.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_by_parent_child(self, parent_id: int, child_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(Feedback)
            .where(Feedback.parent_id == parent_id, Feedback.child_id == child_id)
        )
        return int(count or 0)

    async def get_by_id(self, feedback_id: int) -> Feedback | None:
        return await self.session.scalar(
            select(Feedback).where(Feedback.id == feedback_id)
        )

    async def list_all(
        self, status: str | None, offset: int, limit: int
    ) -> list[Feedback]:
        stmt = select(Feedback)
        if status:
            stmt = stmt.where(Feedback.status == status)
        result = await self.session.scalars(
            stmt.order_by(Feedback.status.asc(), Feedback.created_at.desc(), Feedback.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_all(self, status: str | None) -> int:
        stmt = select(func.count()).select_from(Feedback)
        if status:
            stmt = stmt.where(Feedback.status == status)
        count = await self.session.scalar(stmt)
        return int(count or 0)

    def add(self, feedback: Feedback) -> None:
        self.session.add(feedback)
