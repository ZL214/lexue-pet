from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.common.utils import utcnow
from app.core.exceptions import NotFoundError

from .exceptions import FeedbackAlreadyProcessed
from .models import AiCallLog, AuditLog, Feedback
from .repository import FeedbackRepository


def _to_utc_naive(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class AdminFeedbackService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = FeedbackRepository(session)

    async def list(
        self, status: str | None, page: int, page_size: int
    ) -> dict:
        total = await self.repository.count_all(status)
        rows = await self.repository.list_all(
            status, (page - 1) * page_size, page_size
        )
        return {
            "items": [self._feedback_dict(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def process(
        self, admin_id: int, feedback_id: int, reply_text: str
    ) -> dict:
        feedback = await self.repository.get_by_id(feedback_id)
        if feedback is None:
            raise NotFoundError("反馈不存在")
        if feedback.status == "processed":
            raise FeedbackAlreadyProcessed()

        feedback.status = "processed"
        feedback.reply_text = reply_text
        feedback.handled_by_admin_id = admin_id
        feedback.handled_at = utcnow()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="feedback_process",
            target_type="feedback",
            target_id=feedback.id,
        )
        await self.session.commit()
        return self._feedback_dict(feedback)

    @staticmethod
    def _feedback_dict(feedback: Feedback) -> dict:
        return {
            "id": str(feedback.id),
            "parent_id": str(feedback.parent_id),
            "child_id": str(feedback.child_id),
            "target_type": feedback.target_type,
            "question_id": str(feedback.question_id)
            if feedback.question_id
            else None,
            "tutoring_session_id": str(feedback.tutoring_session_id)
            if feedback.tutoring_session_id
            else None,
            "content": feedback.content,
            "status": feedback.status,
            "reply_text": feedback.reply_text,
            "created_at": feedback.created_at,
            "handled_at": feedback.handled_at,
        }


class AdminLogService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_ai_logs(
        self,
        *,
        call_type: str | None,
        status: str | None,
        child_id: int | None,
        from_dt: datetime | None,
        to_dt: datetime | None,
        page: int,
        page_size: int,
    ) -> dict:
        stmt = select(AiCallLog)
        if call_type:
            stmt = stmt.where(AiCallLog.call_type == call_type)
        if status:
            stmt = stmt.where(AiCallLog.status == status)
        if child_id:
            stmt = stmt.where(AiCallLog.child_id == child_id)
        start, end = _to_utc_naive(from_dt), _to_utc_naive(to_dt)
        if start:
            stmt = stmt.where(AiCallLog.created_at >= start)
        if end:
            stmt = stmt.where(AiCallLog.created_at < end)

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
                    stmt.order_by(AiCallLog.created_at.desc(), AiCallLog.id.desc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [
                {
                    "id": str(row.id),
                    "request_id": row.request_id,
                    "child_id": str(row.child_id) if row.child_id else None,
                    "tutoring_session_id": str(row.tutoring_session_id)
                    if row.tutoring_session_id
                    else None,
                    "call_type": row.call_type,
                    "provider": row.provider,
                    "model": row.model,
                    "status": row.status,
                    "latency_ms": row.latency_ms,
                    "error_code": row.error_code,
                    "created_at": row.created_at,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def list_audit_logs(
        self,
        *,
        actor_type: str | None,
        action_type: str | None,
        outcome: str | None,
        from_dt: datetime | None,
        to_dt: datetime | None,
        page: int,
        page_size: int,
    ) -> dict:
        stmt = select(AuditLog)
        if actor_type:
            stmt = stmt.where(AuditLog.actor_type == actor_type)
        if action_type:
            stmt = stmt.where(AuditLog.action_type == action_type)
        if outcome:
            stmt = stmt.where(AuditLog.outcome == outcome)
        start, end = _to_utc_naive(from_dt), _to_utc_naive(to_dt)
        if start:
            stmt = stmt.where(AuditLog.created_at >= start)
        if end:
            stmt = stmt.where(AuditLog.created_at < end)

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
                    stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [
                {
                    "id": str(row.id),
                    "actor_type": row.actor_type,
                    "actor_id": str(row.actor_id) if row.actor_id else None,
                    "action_type": row.action_type,
                    "target_type": row.target_type,
                    "target_id": str(row.target_id) if row.target_id else None,
                    "outcome": row.outcome,
                    "request_id": row.request_id,
                    "detail": row.detail_json,
                    "created_at": row.created_at,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }
