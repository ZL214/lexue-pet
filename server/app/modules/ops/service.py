from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.common.moderation import find_sensitive, parse_words
from app.common.utils import utcnow
from app.core.exceptions import NotFoundError, SensitiveContent
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService
from app.modules.rewards.config_service import RuleConfigService
from app.modules.tutoring.service import TutoringService

from .exceptions import InvalidFeedbackTarget
from .models import Feedback
from .repository import FeedbackRepository


class FeedbackService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = FeedbackRepository(session)
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.tutoring = TutoringService(session)
        self.config = RuleConfigService(session)

    async def create(
        self, parent_id: int, child_id: int, payload
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        words = parse_words(await self.config.get("content.sensitive_words", ""))
        hit = find_sensitive(payload.content, words)
        if hit is not None:
            await write_audit(
                self.session,
                actor_type="parent",
                actor_id=parent_id,
                action_type="content_blocked",
                target_type="feedback",
                outcome="denied",
                detail={"child_id": child_id, "word": hit},
            )
            await self.session.commit()
            raise SensitiveContent()
        await self._validate_target(child_id, payload)

        now = utcnow()
        feedback = Feedback(
            parent_id=parent_id,
            child_id=child_id,
            target_type=payload.target_type,
            question_id=payload.question_id if payload.target_type == "question" else None,
            tutoring_session_id=payload.tutoring_session_id
            if payload.target_type == "tutoring"
            else None,
            content=payload.content,
            status="pending",
            reply_text=None,
            handled_by_admin_id=None,
            handled_at=None,
            created_at=now,
            updated_at=now,
        )
        self.repository.add(feedback)
        await self.session.commit()
        return {
            "id": str(feedback.id),
            "target_type": feedback.target_type,
            "status": feedback.status,
            "created_at": feedback.created_at,
        }

    async def list(
        self, parent_id: int, child_id: int, page: int, page_size: int
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        total = await self.repository.count_by_parent_child(parent_id, child_id)
        rows = await self.repository.list_by_parent_child(
            parent_id, child_id, (page - 1) * page_size, page_size
        )
        return {
            "items": [
                {
                    "id": str(row.id),
                    "target_type": row.target_type,
                    "question_id": str(row.question_id) if row.question_id else None,
                    "tutoring_session_id": str(row.tutoring_session_id)
                    if row.tutoring_session_id
                    else None,
                    "content": row.content,
                    "status": row.status,
                    "reply_text": row.reply_text,
                    "created_at": row.created_at,
                    "handled_at": row.handled_at,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def _validate_target(self, child_id: int, payload) -> None:
        if payload.target_type == "question":
            if payload.tutoring_session_id is not None or payload.question_id is None:
                raise InvalidFeedbackTarget()
            question = await self.content.get_question(payload.question_id)
            visible = question is not None and (
                question["status"] == "approved"
                or question.get("owner_child_id") == child_id
            )
            if not visible:
                raise NotFoundError("题目不存在或不可见")
        elif payload.target_type == "tutoring":
            if payload.question_id is not None or payload.tutoring_session_id is None:
                raise InvalidFeedbackTarget()
            if not await self.tutoring.belongs_to_child(
                payload.tutoring_session_id, child_id
            ):
                raise NotFoundError("辅导会话不存在")
        elif payload.question_id is not None or payload.tutoring_session_id is not None:
            raise InvalidFeedbackTarget()
