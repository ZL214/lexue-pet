from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import KnowledgeMaterial, KnowledgePoint, Question


class KnowledgePointRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_active(self, offset: int, limit: int) -> list[KnowledgePoint]:
        result = await self.session.scalars(
            select(KnowledgePoint)
            .where(KnowledgePoint.status == "active")
            .order_by(KnowledgePoint.sort_order.asc(), KnowledgePoint.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_active(self) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(KnowledgePoint)
            .where(KnowledgePoint.status == "active")
        )
        return int(count or 0)

    async def list_by_ids(self, ids: list[int]) -> list[KnowledgePoint]:
        result = await self.session.scalars(
            select(KnowledgePoint).where(KnowledgePoint.id.in_(ids))
        )
        return list(result.all())

    async def get_by_code(self, code: str) -> KnowledgePoint | None:
        return await self.session.scalar(
            select(KnowledgePoint).where(KnowledgePoint.code == code)
        )


class KnowledgeMaterialRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_approved(
        self, knowledge_point_id: int, offset: int, limit: int
    ) -> list[KnowledgeMaterial]:
        result = await self.session.scalars(
            select(KnowledgeMaterial)
            .where(
                KnowledgeMaterial.knowledge_point_id == knowledge_point_id,
                KnowledgeMaterial.status == "approved",
            )
            .order_by(KnowledgeMaterial.updated_at.desc(), KnowledgeMaterial.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_approved(self, knowledge_point_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(KnowledgeMaterial)
            .where(
                KnowledgeMaterial.knowledge_point_id == knowledge_point_id,
                KnowledgeMaterial.status == "approved",
            )
        )
        return int(count or 0)


class QuestionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_active_ids(
        self,
        knowledge_point_ids: list[int],
        child_id: int,
        *,
        exclude_tutoring_only: bool = True,
    ) -> list[int]:
        stmt = select(Question.id).where(
            Question.knowledge_point_id.in_(knowledge_point_ids),
            or_(
                Question.status == "approved",
                and_(
                    Question.status == "pending",
                    Question.owner_child_id == child_id,
                ),
            ),
        )
        if exclude_tutoring_only:
            stmt = stmt.where(Question.tutoring_only == 0)
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def list_by_ids(self, ids: list[int]) -> list[Question]:
        if not ids:
            return []
        result = await self.session.scalars(select(Question).where(Question.id.in_(ids)))
        return list(result.all())

    async def get_by_id(self, question_id: int) -> Question | None:
        return await self.session.scalar(select(Question).where(Question.id == question_id))

    async def find_by_stem(self, stem: str) -> Question | None:
        return await self.session.scalar(
            select(Question).where(
                Question.stem == stem,
                Question.status == "approved",
            )
        )
