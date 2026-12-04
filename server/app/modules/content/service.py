from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.accounts.service import AccountService

from .repository import (
    KnowledgeMaterialRepository,
    KnowledgePointRepository,
    QuestionRepository,
)


class ContentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.knowledge_points = KnowledgePointRepository(session)
        self.materials = KnowledgeMaterialRepository(session)
        self.questions = QuestionRepository(session)

    async def list_knowledge_points(self, page: int, page_size: int) -> dict:
        total = await self.knowledge_points.count_active()
        items = await self.knowledge_points.list_active((page - 1) * page_size, page_size)
        return {
            "items": [
                {
                    "id": str(item.id),
                    "code": item.code,
                    "name": item.name,
                    "description": item.description,
                    "sort_order": item.sort_order,
                }
                for item in items
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def list_materials(
        self, knowledge_point_id: int, page: int, page_size: int
    ) -> dict:
        total = await self.materials.count_approved(knowledge_point_id)
        items = await self.materials.list_approved(
            knowledge_point_id, (page - 1) * page_size, page_size
        )
        return {
            "items": [
                {
                    "id": str(item.id),
                    "title": item.title,
                    "content": item.content,
                    "version": item.version,
                    "updated_at": item.updated_at,
                }
                for item in items
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    # ---------- 供任务组卷与判分使用 ----------
    async def require_active_knowledge_points(self, ids: list[int]) -> None:
        points = await self.knowledge_points.list_by_ids(ids)
        active_ids = {point.id for point in points if point.status == "active"}
        if len(active_ids) != len(set(ids)):
            raise NotFoundError("知识点不存在或已停用")

    async def get_active_question_ids(
        self,
        knowledge_point_ids: list[int],
        child_id: int,
        *,
        exclude_tutoring_only: bool = True,
    ) -> list[int]:
        return await self.questions.list_active_ids(
            knowledge_point_ids,
            child_id,
            exclude_tutoring_only=exclude_tutoring_only,
        )

    async def get_questions_map(self, ids: list[int]) -> dict[int, dict]:
        questions = await self.questions.list_by_ids(ids)
        return {question.id: self._question_dict(question) for question in questions}

    async def get_question(self, question_id: int) -> dict | None:
        question = await self.questions.get_by_id(question_id)
        return self._question_dict(question) if question else None

    async def find_question_by_stem(self, stem: str) -> dict | None:
        question = await self.questions.find_by_stem(stem.strip())
        return self._question_dict(question) if question else None

    async def get_knowledge_point_name(self, knowledge_point_id: int) -> str | None:
        points = await self.knowledge_points.list_by_ids([knowledge_point_id])
        return points[0].name if points else None

    async def find_knowledge_point_by_code(self, code: str) -> dict | None:
        point = await self.knowledge_points.get_by_code(code)
        if point is None or point.status != "active":
            return None
        return {"id": point.id, "code": point.code, "name": point.name}

    @staticmethod
    def _question_dict(question) -> dict:
        return {
            "id": question.id,
            "knowledge_point_id": question.knowledge_point_id,
            "question_type": question.question_type,
            "difficulty": question.difficulty,
            "stem": question.stem,
            "options": question.options_json,
            "standard_answer": question.standard_answer,
            "explanation": question.explanation,
            "tutoring_only": bool(question.tutoring_only),
            "status": question.status,
            "created_by_admin_id": question.created_by_admin_id,
            "created_by_parent_id": question.created_by_parent_id,
            "owner_child_id": question.owner_child_id,
            "review_note": question.review_note,
        }
