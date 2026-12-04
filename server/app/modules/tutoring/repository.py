from datetime import datetime

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import TutoringSession, TutoringTurn


class TutoringRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, session_id: int) -> TutoringSession | None:
        return await self.session.scalar(
            select(TutoringSession).where(TutoringSession.id == session_id)
        )

    async def list_by_child(
        self, child_id: int, offset: int, limit: int
    ) -> list[TutoringSession]:
        result = await self.session.scalars(
            select(TutoringSession)
            .where(TutoringSession.child_id == child_id)
            .order_by(TutoringSession.started_at.desc(), TutoringSession.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_by_child(self, child_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(TutoringSession)
            .where(TutoringSession.child_id == child_id)
        )
        return int(count or 0)

    async def has_tutor_reply_after(self, session_id: int, turn_no: int) -> bool:
        """该学生轮次之后是否已生成讲解（生成后不允许再改转写）。"""
        exists = await self.session.scalar(
            select(TutoringTurn.id)
            .where(
                TutoringTurn.session_id == session_id,
                TutoringTurn.speaker == "tutor",
                TutoringTurn.turn_no > turn_no,
            )
            .limit(1)
        )
        return exists is not None

    async def list_turns(self, session_id: int) -> list[TutoringTurn]:
        result = await self.session.scalars(
            select(TutoringTurn)
            .where(TutoringTurn.session_id == session_id)
            .order_by(TutoringTurn.turn_no.asc(), TutoringTurn.id.asc())
        )
        return list(result.all())

    async def get_turn(self, turn_id: int) -> TutoringTurn | None:
        return await self.session.scalar(
            select(TutoringTurn).where(TutoringTurn.id == turn_id)
        )

    async def count_turns_by_sessions(self, session_ids: list[int]) -> dict[int, int]:
        if not session_ids:
            return {}
        result = await self.session.execute(
            select(TutoringTurn.session_id, func.count())
            .where(TutoringTurn.session_id.in_(session_ids))
            .group_by(TutoringTurn.session_id)
        )
        return {int(session_id): int(count) for session_id, count in result.all()}

    async def first_tutor_turns(self, session_ids: list[int]) -> dict[int, TutoringTurn]:
        if not session_ids:
            return {}
        result = await self.session.scalars(
            select(TutoringTurn)
            .where(
                TutoringTurn.session_id.in_(session_ids),
                TutoringTurn.speaker == "tutor",
            )
            .order_by(TutoringTurn.session_id.asc(), TutoringTurn.turn_no.asc())
        )
        turns: dict[int, TutoringTurn] = {}
        for turn in result.all():
            turns.setdefault(turn.session_id, turn)
        return turns

    async def count_today_used(self, child_id: int, start_utc: datetime, end_utc: datetime) -> int:
        # 配额按「讲解实际发生日」计数（TutoringTurn.created_at），跨零点会话不会错算到前一天
        count = await self.session.scalar(
            select(func.count(distinct(TutoringSession.id)))
            .select_from(TutoringSession)
            .join(TutoringTurn, TutoringTurn.session_id == TutoringSession.id)
            .where(
                TutoringSession.child_id == child_id,
                TutoringTurn.created_at >= start_utc,
                TutoringTurn.created_at < end_utc,
                TutoringTurn.speaker == "tutor",
            )
        )
        return int(count or 0)

    async def list_between(
        self,
        child_id: int,
        start_utc: datetime | None,
        end_utc: datetime | None,
    ) -> list[TutoringSession]:
        stmt = select(TutoringSession).where(TutoringSession.child_id == child_id)
        if start_utc is not None:
            stmt = stmt.where(TutoringSession.started_at >= start_utc)
        if end_utc is not None:
            stmt = stmt.where(TutoringSession.started_at < end_utc)
        result = await self.session.scalars(
            stmt.order_by(TutoringSession.started_at.desc(), TutoringSession.id.desc())
        )
        return list(result.all())
