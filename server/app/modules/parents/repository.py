from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.content.models import Question


class ParentQuestionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, question_id: int) -> Question | None:
        return await self.session.scalar(select(Question).where(Question.id == question_id))

    async def get_owned(
        self, question_id: int, parent_id: int, child_id: int
    ) -> Question | None:
        return await self.session.scalar(
            select(Question).where(
                Question.id == question_id,
                Question.created_by_parent_id == parent_id,
                Question.owner_child_id == child_id,
            )
        )

    async def list_by_parent_child(
        self,
        parent_id: int,
        child_id: int,
        *,
        status: str | None,
        offset: int,
        limit: int,
    ) -> list[Question]:
        stmt = select(Question).where(
            Question.created_by_parent_id == parent_id,
            Question.owner_child_id == child_id,
        )
        if status:
            stmt = stmt.where(Question.status == status)
        stmt = (
            stmt.order_by(Question.updated_at.desc(), Question.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def count_by_parent_child(
        self, parent_id: int, child_id: int, *, status: str | None
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(Question)
            .where(
                Question.created_by_parent_id == parent_id,
                Question.owner_child_id == child_id,
            )
        )
        if status:
            stmt = stmt.where(Question.status == status)
        count = await self.session.scalar(stmt)
        return int(count or 0)

    def add(self, question: Question) -> None:
        self.session.add(question)
