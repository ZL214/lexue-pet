from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.common.moderation import find_sensitive, parse_words
from app.common.utils import utcnow
from app.core.exceptions import NotFoundError, SensitiveContent
from app.modules.accounts.service import AccountService
from app.modules.content.exceptions import QuestionNotEditable
from app.modules.content.models import Question
from app.modules.content.question_validation import validate_question_payload
from app.modules.content.service import ContentService
from app.modules.rewards.config_service import RuleConfigService

from .repository import ParentQuestionRepository


class ParentQuestionService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.repository = ParentQuestionRepository(session)
        self.config = RuleConfigService(session)

    async def _ensure_clean(
        self, parent_id: int, child_id: int, payload, action: str, target_id: int | None
    ) -> None:
        """家长提交的题目/解析含不当用语时拒绝并留审计（敏感内容处理）。"""
        words = parse_words(await self.config.get("content.sensitive_words", ""))
        text = " ".join(
            [
                payload.stem or "",
                payload.explanation or "",
                " ".join(payload.options or []),
            ]
        )
        hit = find_sensitive(text, words)
        if hit is None:
            return
        await write_audit(
            self.session,
            actor_type="parent",
            actor_id=parent_id,
            action_type="content_blocked",
            target_type="question",
            target_id=target_id,
            outcome="denied",
            detail={"child_id": child_id, "action": action, "word": hit},
        )
        await self.session.commit()
        raise SensitiveContent()

    async def create(self, parent_id: int, child_id: int, payload) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.content.require_active_knowledge_points([payload.knowledge_point_id])
        await self._ensure_clean(parent_id, child_id, payload, "create", None)
        normalized = validate_question_payload(
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            stem=payload.stem,
            options=payload.options,
            standard_answer=payload.standard_answer,
            explanation=payload.explanation,
        )
        question = Question(
            knowledge_point_id=payload.knowledge_point_id,
            status="pending",
            version=1,
            created_by_admin_id=None,
            created_by_parent_id=parent_id,
            owner_child_id=child_id,
            reviewed_by_admin_id=None,
            reviewed_at=None,
            review_note=None,
            **normalized,
        )
        self.repository.add(question)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="parent",
            actor_id=parent_id,
            action_type="question_submit",
            target_type="question",
            target_id=question.id,
            detail={"child_id": child_id, "question_type": question.question_type},
        )
        await self.session.commit()
        return self._serialize(question)

    async def list_questions(
        self,
        parent_id: int,
        child_id: int,
        *,
        status: str | None,
        page: int,
        page_size: int,
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        total = await self.repository.count_by_parent_child(
            parent_id, child_id, status=status
        )
        rows = await self.repository.list_by_parent_child(
            parent_id,
            child_id,
            status=status,
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        return {
            "items": [self._serialize(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def update(
        self, parent_id: int, child_id: int, question_id: int, payload
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        question = await self.repository.get_owned(question_id, parent_id, child_id)
        if question is None:
            raise NotFoundError("题目不存在")
        if question.status != "pending":
            raise QuestionNotEditable()

        await self.content.require_active_knowledge_points([payload.knowledge_point_id])
        await self._ensure_clean(parent_id, child_id, payload, "update", question.id)
        normalized = validate_question_payload(
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            stem=payload.stem,
            options=payload.options,
            standard_answer=payload.standard_answer,
            explanation=payload.explanation,
        )
        for key, value in normalized.items():
            setattr(question, key, value)
        question.knowledge_point_id = payload.knowledge_point_id
        question.status = "pending"
        question.version += 1
        question.reviewed_by_admin_id = None
        question.reviewed_at = None
        question.review_note = None
        await write_audit(
            self.session,
            actor_type="parent",
            actor_id=parent_id,
            action_type="question_update",
            target_type="question",
            target_id=question.id,
            detail={"child_id": child_id, "version": question.version},
        )
        await self.session.commit()
        return self._serialize(question)

    async def withdraw(self, parent_id: int, child_id: int, question_id: int) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        question = await self.repository.get_owned(question_id, parent_id, child_id)
        if question is None:
            raise NotFoundError("题目不存在")
        if question.status != "pending":
            raise QuestionNotEditable()

        question.status = "withdrawn"
        question.review_note = "家长撤回"
        question.reviewed_by_admin_id = None
        question.reviewed_at = utcnow()

        from app.modules.plan.service import PlanService

        await PlanService(self.session).skip_question_items(question.id, child_id)
        await write_audit(
            self.session,
            actor_type="parent",
            actor_id=parent_id,
            action_type="question_withdraw",
            target_type="question",
            target_id=question.id,
            detail={"child_id": child_id},
        )
        await self.session.commit()
        return self._serialize(question)

    @staticmethod
    def _serialize(question: Question) -> dict:
        return {
            "id": str(question.id),
            "knowledge_point_id": str(question.knowledge_point_id),
            "question_type": question.question_type,
            "difficulty": question.difficulty,
            "stem": question.stem,
            "options": question.options_json,
            "standard_answer": question.standard_answer,
            "explanation": question.explanation,
            "tutoring_only": int(question.tutoring_only),
            "status": question.status,
            "review_note": question.review_note,
            "version": question.version,
        }
