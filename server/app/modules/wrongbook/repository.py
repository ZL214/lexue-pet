from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import WrongQuestion


class WrongQuestionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, wrong_id: int) -> WrongQuestion | None:
        return await self.session.scalar(
            select(WrongQuestion).where(WrongQuestion.id == wrong_id)
        )

    async def get_by_child_question(
        self, child_id: int, question_id: int
    ) -> WrongQuestion | None:
        return await self.session.scalar(
            select(WrongQuestion).where(
                WrongQuestion.child_id == child_id,
                WrongQuestion.question_id == question_id,
            )
        )

    async def list_by_child(
        self,
        child_id: int,
        *,
        status: str | None,
        knowledge_point_id: int | None,
        offset: int,
        limit: int,
    ) -> list[WrongQuestion]:
        stmt = select(WrongQuestion).where(WrongQuestion.child_id == child_id)
        if status:
            stmt = stmt.where(WrongQuestion.status == status)
        if knowledge_point_id:
            stmt = stmt.where(WrongQuestion.knowledge_point_id == knowledge_point_id)
        stmt = (
            stmt.order_by(WrongQuestion.first_wrong_at.desc(), WrongQuestion.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def count_by_child(
        self,
        child_id: int,
        *,
        status: str | None,
        knowledge_point_id: int | None,
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(WrongQuestion)
            .where(WrongQuestion.child_id == child_id)
        )
        if status:
            stmt = stmt.where(WrongQuestion.status == status)
        if knowledge_point_id:
            stmt = stmt.where(WrongQuestion.knowledge_point_id == knowledge_point_id)
        count = await self.session.scalar(stmt)
        return int(count or 0)

    async def list_learning(self, child_id: int, limit: int) -> list[WrongQuestion]:
        result = await self.session.scalars(
            select(WrongQuestion)
            .where(
                WrongQuestion.child_id == child_id,
                WrongQuestion.status == "learning",
            )
            .order_by(WrongQuestion.first_wrong_at.asc(), WrongQuestion.id.asc())
            .limit(limit)
        )
        return list(result.all())

    async def list_between(
        self,
        child_id: int,
        start_utc: datetime | None,
        end_utc: datetime | None,
    ) -> list[WrongQuestion]:
        stmt = select(WrongQuestion).where(WrongQuestion.child_id == child_id)
        if start_utc is not None:
            stmt = stmt.where(WrongQuestion.first_wrong_at >= start_utc)
        if end_utc is not None:
            stmt = stmt.where(WrongQuestion.first_wrong_at < end_utc)
        result = await self.session.scalars(
            stmt.order_by(WrongQuestion.first_wrong_at.desc(), WrongQuestion.id.desc())
        )
        return list(result.all())

    async def latest_tutoring_session(self, child_id: int, question_id: int):
        """该孩子这道题最近一次辅导会话（用于错题本展示原图与确认文本）。"""
        from app.modules.tutoring.models import TutoringSession

        return await self.session.scalar(
            select(TutoringSession)
            .where(
                TutoringSession.child_id == child_id,
                TutoringSession.question_id == question_id,
            )
            .order_by(TutoringSession.started_at.desc(), TutoringSession.id.desc())
            .limit(1)
        )

    def add(self, wrong: WrongQuestion) -> None:
        self.session.add(wrong)
