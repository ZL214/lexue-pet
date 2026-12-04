from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import AnswerRecord


class AnswerRecordRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def count_tutor_turns_for_question(
        self, child_id: int, question_id: int
    ) -> int:
        """该孩子是否曾就这道题看过辅导提示（用于判定「独立改正」）。"""
        from app.modules.tutoring.models import TutoringSession, TutoringTurn

        count = await self.session.scalar(
            select(func.count())
            .select_from(TutoringTurn)
            .join(TutoringSession, TutoringSession.id == TutoringTurn.session_id)
            .where(
                TutoringSession.child_id == child_id,
                TutoringSession.question_id == question_id,
                TutoringTurn.speaker == "tutor",
            )
        )
        return int(count or 0)

    async def count_attempts(self, task_item_id: int, question_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(AnswerRecord)
            .where(
                AnswerRecord.task_item_id == task_item_id,
                AnswerRecord.question_id == question_id,
            )
        )
        return int(count or 0)

    async def has_answers_for_items(self, item_ids: list[int]) -> bool:
        if not item_ids:
            return False
        exists = await self.session.scalar(
            select(AnswerRecord.id)
            .where(AnswerRecord.task_item_id.in_(item_ids))
            .limit(1)
        )
        return exists is not None

    async def list_first_attempts(self, item_ids: list[int]) -> list[AnswerRecord]:
        if not item_ids:
            return []
        result = await self.session.scalars(
            select(AnswerRecord).where(
                AnswerRecord.task_item_id.in_(item_ids),
                AnswerRecord.attempt_no == 1,
            )
        )
        return list(result.all())

    async def list_by_child_question(
        self, child_id: int, question_id: int
    ) -> list[AnswerRecord]:
        result = await self.session.scalars(
            select(AnswerRecord)
            .where(
                AnswerRecord.child_id == child_id,
                AnswerRecord.question_id == question_id,
            )
            .order_by(AnswerRecord.answered_at.asc(), AnswerRecord.id.asc())
        )
        return list(result.all())

    async def list_between(
        self,
        child_id: int,
        start_utc: datetime | None,
        end_utc: datetime | None,
    ) -> list[AnswerRecord]:
        stmt = select(AnswerRecord).where(AnswerRecord.child_id == child_id)
        if start_utc is not None:
            stmt = stmt.where(AnswerRecord.answered_at >= start_utc)
        if end_utc is not None:
            stmt = stmt.where(AnswerRecord.answered_at < end_utc)
        result = await self.session.scalars(
            stmt.order_by(AnswerRecord.answered_at.asc(), AnswerRecord.id.asc())
        )
        return list(result.all())

    def add(self, answer: AnswerRecord) -> None:
        self.session.add(answer)
