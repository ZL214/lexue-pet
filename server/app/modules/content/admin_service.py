from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.common.utils import utcnow
from app.core.exceptions import NotFoundError
from app.modules.accounts.models import ChildProfile
from app.modules.content.exceptions import (
    InvalidQuestion,
    InvalidStatusTransition,
    QuestionNotEditable,
)
from app.modules.content.models import KnowledgePoint, Question
from app.modules.content.question_validation import validate_question_payload

_ADMIN_TRANSITIONS = {
    "draft": {"pending", "approved"},
    "pending": {"approved", "draft"},
    "approved": {"offline"},
    "offline": {"pending", "approved"},
}


class AdminQuestionService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, admin_id: int, payload) -> dict:
        point = await self.session.scalar(
            select(KnowledgePoint).where(
                KnowledgePoint.id == payload.knowledge_point_id,
                KnowledgePoint.status == "active",
            )
        )
        if point is None:
            raise NotFoundError("知识点不存在或已停用")

        normalized = validate_question_payload(
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            stem=payload.stem,
            options=payload.options,
            standard_answer=payload.standard_answer,
            explanation=payload.explanation,
        )
        status = "approved" if payload.publish else "draft"
        question = Question(
            knowledge_point_id=payload.knowledge_point_id,
            status=status,
            version=1,
            created_by_admin_id=admin_id,
            created_by_parent_id=None,
            owner_child_id=None,
            reviewed_by_admin_id=admin_id if payload.publish else None,
            reviewed_at=utcnow() if payload.publish else None,
            review_note=None,
            **normalized,
        )
        self.session.add(question)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="question_create",
            target_type="question",
            target_id=question.id,
            detail={"status": status, "question_type": question.question_type},
        )
        await self.session.commit()
        return await self.detail(question.id)

    async def draft(self, admin_id: int, payload) -> dict:
        """用本地模型生成题目草稿：只返回建议内容，不入库，审核后走创建接口。"""
        point = await self.session.scalar(
            select(KnowledgePoint).where(
                KnowledgePoint.id == payload.knowledge_point_id,
                KnowledgePoint.status == "active",
            )
        )
        if point is None:
            raise NotFoundError("知识点不存在或已停用")

        from app.agents.question_drafter import draft_question

        draft = await draft_question(
            knowledge_point_name=point.name,
            question_type=payload.question_type,
            difficulty=payload.difficulty,
        )
        # 生成内容先过与人工录入相同的校验，校验不过直接拒绝，避免脏数据
        normalized = validate_question_payload(
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            stem=draft["stem"],
            options=draft.get("options"),
            standard_answer=draft["standard_answer"],
            explanation=draft["explanation"],
        )
        return {
            "knowledge_point_id": str(point.id),
            "knowledge_point_name": point.name,
            "question_type": normalized["question_type"],
            "difficulty": normalized["difficulty"],
            "stem": normalized["stem"],
            "options": normalized["options_json"],
            "standard_answer": normalized["standard_answer"],
            "explanation": normalized["explanation"],
            "source": "ai_draft",
            "note": "AI 生成草稿，未入库；请审核后调用创建接口保存（publish=false 为草稿）",
        }

    async def list_questions(
        self,
        *,
        status: str | None,
        source: str | None,
        knowledge_point_id: int | None,
        question_type: str | None,
        keyword: str | None,
        page: int,
        page_size: int,
    ) -> dict:
        stmt = select(Question)
        if status:
            stmt = stmt.where(Question.status == status)
        if source == "parent":
            stmt = stmt.where(Question.created_by_parent_id.is_not(None))
        elif source == "admin":
            stmt = stmt.where(Question.created_by_admin_id.is_not(None))
        elif source == "generated":
            stmt = stmt.where(
                Question.created_by_admin_id.is_(None),
                Question.created_by_parent_id.is_(None),
            )
        if knowledge_point_id:
            stmt = stmt.where(Question.knowledge_point_id == knowledge_point_id)
        if question_type:
            stmt = stmt.where(Question.question_type == question_type)
        if keyword:
            stmt = stmt.where(Question.stem.like(f"%{keyword.strip()}%"))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = int((await self.session.scalar(count_stmt)) or 0)
        rows = list(
            (
                await self.session.scalars(
                    stmt.order_by(Question.updated_at.desc(), Question.id.desc())
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        child_ids = {row.owner_child_id for row in rows if row.owner_child_id}
        child_map: dict[int, str] = {}
        if child_ids:
            children = (
                await self.session.scalars(
                    select(ChildProfile).where(ChildProfile.id.in_(child_ids))
                )
            ).all()
            child_map = {child.id: child.nickname for child in children}

        return {
            "items": [
                {
                    "id": str(row.id),
                    "knowledge_point_id": str(row.knowledge_point_id),
                    "question_type": row.question_type,
                    "difficulty": row.difficulty,
                    "stem": row.stem,
                    "status": row.status,
                    "version": row.version,
                    "source": self._source(row),
                    "created_by_parent_id": str(row.created_by_parent_id)
                    if row.created_by_parent_id
                    else None,
                    "owner_child_id": str(row.owner_child_id)
                    if row.owner_child_id
                    else None,
                    "child_nickname": child_map.get(row.owner_child_id)
                    if row.owner_child_id
                    else None,
                    "review_note": row.review_note,
                    "updated_at": row.updated_at,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def detail(self, question_id: int) -> dict:
        question = await self.session.scalar(
            select(Question).where(Question.id == question_id)
        )
        if question is None:
            raise NotFoundError("题目不存在")
        child_nickname = None
        if question.owner_child_id:
            child = await self.session.scalar(
                select(ChildProfile).where(ChildProfile.id == question.owner_child_id)
            )
            child_nickname = child.nickname if child else None
        return self._serialize(question, child_nickname)

    async def update(self, admin_id: int, question_id: int, payload) -> dict:
        question = await self.session.scalar(
            select(Question).where(Question.id == question_id)
        )
        if question is None:
            raise NotFoundError("题目不存在")
        if question.status not in ("draft", "pending"):
            raise QuestionNotEditable()

        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise InvalidQuestion("至少提供一个要修改的字段")

        merged = {
            "question_type": question.question_type,
            "difficulty": data.get("difficulty", question.difficulty),
            "stem": data.get("stem", question.stem),
            "options": data.get("options", question.options_json),
            "standard_answer": data.get("standard_answer", question.standard_answer),
            "explanation": data.get("explanation", question.explanation),
        }
        normalized = validate_question_payload(**merged)
        for key, value in normalized.items():
            setattr(question, key, value)
        if data.get("tutoring_only") is not None:
            question.tutoring_only = bool(data["tutoring_only"])
        question.version += 1
        question.reviewed_by_admin_id = None
        question.reviewed_at = None
        question.review_note = None

        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="question_update",
            target_type="question",
            target_id=question.id,
            detail={"version": question.version, "fields": sorted(data)},
        )
        await self.session.commit()
        return await self.detail(question.id)

    async def transition(
        self,
        admin_id: int,
        question_id: int,
        to_status: str,
        review_note: str | None,
    ) -> dict:
        question = await self.session.scalar(
            select(Question).where(Question.id == question_id)
        )
        if question is None:
            raise NotFoundError("题目不存在")

        from_status = question.status
        if question.created_by_parent_id is not None:
            await self._transition_parent_question(
                admin_id, question, to_status, review_note
            )
        else:
            await self._transition_admin_question(
                admin_id, question, to_status, review_note
            )

        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type=f"question_{to_status}",
            target_type="question",
            target_id=question.id,
            detail={
                "from": from_status,
                "to": to_status,
                "review_note": review_note,
            },
        )
        await self.session.commit()
        return await self.detail(question.id)

    async def _transition_parent_question(
        self,
        admin_id: int,
        question: Question,
        to_status: str,
        review_note: str | None,
    ) -> None:
        if question.status != "pending" or to_status not in {"approved", "rejected"}:
            raise InvalidStatusTransition("家长投稿只允许待审核→通过/驳回")
        if to_status == "rejected" and not review_note:
            raise InvalidQuestion("驳回必须填写原因")

        question.status = to_status
        question.reviewed_by_admin_id = admin_id
        question.reviewed_at = utcnow()
        question.review_note = review_note if to_status == "rejected" else None

        if to_status == "rejected" and question.owner_child_id:
            from app.modules.plan.service import PlanService

            await PlanService(self.session).skip_question_items(
                question.id, question.owner_child_id
            )

    async def _transition_admin_question(
        self,
        admin_id: int,
        question: Question,
        to_status: str,
        review_note: str | None,
    ) -> None:
        allowed = _ADMIN_TRANSITIONS.get(question.status, set())
        if to_status not in allowed:
            raise InvalidStatusTransition(
                f"管理员题目不允许 {question.status} → {to_status}"
            )

        question.status = to_status
        if to_status == "approved":
            question.reviewed_by_admin_id = admin_id
            question.reviewed_at = utcnow()
            question.review_note = None
        elif to_status == "offline":
            question.review_note = review_note
            # FR-QU-06：题目下架后，未作答任务项自动跳过并重算任务，避免任务永久卡住
            from app.modules.plan.service import PlanService

            await PlanService(self.session).skip_question_items_for_all(question.id)
        else:
            question.reviewed_by_admin_id = None
            question.reviewed_at = None
            question.review_note = None

    @staticmethod
    def _source(question: Question) -> str:
        if question.created_by_parent_id is not None:
            return "parent"
        if question.created_by_admin_id is None:
            return "generated"
        return "admin"

    @classmethod
    def _serialize(cls, question: Question, child_nickname: str | None) -> dict:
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
            "version": question.version,
            "source": cls._source(question),
            "created_by_admin_id": str(question.created_by_admin_id)
            if question.created_by_admin_id
            else None,
            "created_by_parent_id": str(question.created_by_parent_id)
            if question.created_by_parent_id
            else None,
            "owner_child_id": str(question.owner_child_id)
            if question.owner_child_id
            else None,
            "child_nickname": child_nickname,
            "reviewed_by_admin_id": str(question.reviewed_by_admin_id)
            if question.reviewed_by_admin_id
            else None,
            "reviewed_at": question.reviewed_at,
            "review_note": question.review_note,
            "created_at": question.created_at,
            "updated_at": question.updated_at,
        }
