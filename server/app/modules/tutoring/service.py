from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import shanghai_today
from app.core.exceptions import NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService
from app.modules.rewards.repository import shanghai_day_bounds_utc

from .models import TutoringSession, TutoringTurn
from .repository import TutoringRepository


def _snippet(value: str | None, limit: int) -> str | None:
    if not value:
        return None
    text = " ".join(value.split())
    return text if len(text) <= limit else f"{text[:limit]}…"


class TutoringService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = TutoringRepository(session)
        self.accounts = AccountService(session)
        self.content = ContentService(session)

    async def list_parent_summaries(
        self, parent_id: int, child_id: int, page: int, page_size: int
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        total = await self.repository.count_by_child(child_id)
        sessions = await self.repository.list_by_child(
            child_id, (page - 1) * page_size, page_size
        )
        session_ids = [session.id for session in sessions]
        turn_counts = await self.repository.count_turns_by_sessions(session_ids)
        first_turns = await self.repository.first_tutor_turns(session_ids)
        return {
            "items": [
                {
                    "id": str(session.id),
                    "started_at": session.started_at,
                    "ended_at": session.ended_at,
                    "match_type": session.match_type,
                    "knowledge_point_id": str(session.knowledge_point_id)
                    if session.knowledge_point_id
                    else None,
                    "turn_count": turn_counts.get(session.id, 0),
                    "is_degraded": bool(session.is_degraded),
                    "summary_excerpt": self._excerpt(session, first_turns.get(session.id)),
                }
                for session in sessions
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def get_parent_summary(
        self, parent_id: int, child_id: int, session_id: int
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        session = await self.repository.get_by_id(session_id)
        if session is None or session.child_id != child_id:
            raise NotFoundError("辅导会话不存在")

        turns = await self.repository.list_turns(session_id)
        question_excerpt = None
        if session.question_id:
            question = await self.content.get_question(session.question_id)
            if question:
                question_excerpt = _snippet(question["stem"], 80)
        question_excerpt = question_excerpt or _snippet(session.confirmed_text, 80)

        ask_types = sorted(
            {
                turn.ask_type
                for turn in turns
                if turn.speaker == "student" and turn.ask_type
            }
        )
        hint_steps = [
            {
                "step_no": turn.step_no or turn.turn_no,
                "summary": _snippet(turn.content_text, 80),
            }
            for turn in turns
            if turn.speaker == "tutor" and turn.content_text
        ]
        return {
            "id": str(session.id),
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "question_excerpt": question_excerpt,
            "ask_types": ask_types,
            "hint_steps": hint_steps,
            "is_degraded": bool(session.is_degraded),
        }

    async def get_admin_detail(self, session_id: int) -> dict:
        session = await self.repository.get_by_id(session_id)
        if session is None:
            raise NotFoundError("辅导会话不存在")
        turns = await self.repository.list_turns(session_id)
        return {
            "id": str(session.id),
            "child_id": str(session.child_id),
            "question_id": str(session.question_id) if session.question_id else None,
            "knowledge_point_id": str(session.knowledge_point_id)
            if session.knowledge_point_id
            else None,
            "match_type": session.match_type,
            "status": session.status,
            "confirmed_text": session.confirmed_text,
            "is_degraded": bool(session.is_degraded),
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "turns": [
                {
                    "turn_no": turn.turn_no,
                    "speaker": turn.speaker,
                    "ask_type": turn.ask_type,
                    "transcript_text": turn.transcript_text,
                    "content_text": turn.content_text,
                    "step_no": turn.step_no,
                    "is_degraded": bool(turn.is_degraded),
                }
                for turn in turns
            ],
        }

    async def belongs_to_child(self, session_id: int, child_id: int) -> bool:
        session = await self.repository.get_by_id(session_id)
        return session is not None and session.child_id == child_id

    async def today_used(self, child_id: int) -> int:
        start_utc, end_utc = shanghai_day_bounds_utc(shanghai_today())
        return await self.repository.count_today_used(child_id, start_utc, end_utc)

    async def list_sessions_between(
        self,
        child_id: int,
        start_utc: datetime | None,
        end_utc: datetime | None,
    ) -> list[dict]:
        sessions = await self.repository.list_between(child_id, start_utc, end_utc)
        return [
            {
                "id": session.id,
                "started_at": session.started_at,
                "ended_at": session.ended_at,
                "match_type": session.match_type,
                "knowledge_point_id": session.knowledge_point_id,
                "confirmed_text": session.confirmed_text,
                "is_degraded": bool(session.is_degraded),
            }
            for session in sessions
        ]

    @staticmethod
    def _excerpt(session: TutoringSession, first_turn: TutoringTurn | None) -> str | None:
        if first_turn and first_turn.content_text:
            return _snippet(first_turn.content_text, 60)
        return _snippet(session.confirmed_text, 60)
