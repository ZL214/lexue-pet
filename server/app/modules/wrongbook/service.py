from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utcnow
from app.core.exceptions import ForbiddenError, NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService

from .models import WrongQuestion
from .repository import WrongQuestionRepository


class WrongbookService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.repository = WrongQuestionRepository(session)

    async def list_wrong_questions(
        self,
        account_id: int,
        child_id: int,
        *,
        status: str | None,
        knowledge_point_id: int | None,
        page: int,
        page_size: int,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        total = await self.repository.count_by_child(
            child_id, status=status, knowledge_point_id=knowledge_point_id
        )
        rows = await self.repository.list_by_child(
            child_id,
            status=status,
            knowledge_point_id=knowledge_point_id,
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        questions = await self.content.get_questions_map([row.question_id for row in rows])
        items = []
        for row in rows:
            question = questions.get(row.question_id)
            items.append(
                {
                    "id": str(row.id),
                    "question": {
                        "id": str(row.question_id),
                        "question_type": question["question_type"],
                        "stem": question["stem"],
                    }
                    if question
                    else None,
                    "knowledge_point_id": str(row.knowledge_point_id),
                    "status": row.status,
                    "first_wrong_at": row.first_wrong_at,
                    "mastered_at": row.mastered_at,
                    "review_count": row.review_count,
                }
            )
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def get_detail(
        self,
        account_id: int,
        child_id: int,
        wrong_id: int,
        *,
        include_judge_detail: bool,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        wrong = await self.repository.get_by_id(wrong_id)
        if wrong is None:
            raise NotFoundError("错题不存在")
        if wrong.child_id != child_id:
            raise ForbiddenError("不能查看其他孩子的错题")

        question = await self.content.get_question(wrong.question_id)
        if question is None:
            raise NotFoundError("题目不存在")

        from app.modules.grading.service import GradingService

        answers = await GradingService(self.session).get_question_answer_history(
            child_id, wrong.question_id
        )
        first_answer = next(
            (item for item in answers if item["id"] == str(wrong.first_answer_record_id)),
            answers[0] if answers else None,
        )
        latest_answer = answers[-1] if answers else None

        knowledge_point_name = await self.content.get_knowledge_point_name(
            question["knowledge_point_id"]
        )

        # 图文错题本：关联最近一次辅导会话的题目原图与确认文本（无则为 null）
        tutoring_session = await self.repository.latest_tutoring_session(
            child_id, wrong.question_id
        )
        tutoring = None
        if tutoring_session is not None:
            tutoring = {
                "session_id": str(tutoring_session.id),
                "image_url": (
                    f"/api/v1/children/{child_id}/tutoring/sessions/"
                    f"{tutoring_session.id}/image"
                    if tutoring_session.original_image_path
                    else None
                ),
                "recognized_text": tutoring_session.recognized_text,
                "confirmed_text": tutoring_session.confirmed_text,
                "started_at": tutoring_session.started_at,
            }

        detail = {
            "id": str(wrong.id),
            "question": {
                "id": str(question["id"]),
                "question_type": question["question_type"],
                "stem": question["stem"],
                "options": question["options"],
            },
            "knowledge_point": {
                "id": str(question["knowledge_point_id"]),
                "name": knowledge_point_name,
            },
            "tutoring": tutoring,
            "first_answer": first_answer,
            "latest_answer": latest_answer,
            "correct_answer": question["standard_answer"],
            "explanation": question["explanation"],
            "status": wrong.status,
            "first_wrong_at": wrong.first_wrong_at,
            "mastered_at": wrong.mastered_at,
            "review_count": wrong.review_count,
        }
        if include_judge_detail and latest_answer is not None:
            detail["judge_detail"] = latest_answer.get("judge_detail")
        return detail

    # ---------- 供判分模块调用 ----------
    async def record_first_wrong(
        self,
        child_id: int,
        question_id: int,
        knowledge_point_id: int,
        answer_record_id: int,
        answered_at: datetime,
    ) -> dict:
        existing = await self.repository.get_by_child_question(child_id, question_id)
        if existing is not None:
            return {"id": existing.id, "status": existing.status}

        wrong = WrongQuestion(
            child_id=child_id,
            question_id=question_id,
            knowledge_point_id=knowledge_point_id,
            first_answer_record_id=answer_record_id,
            status="learning",
            first_wrong_at=answered_at,
            review_count=0,
        )
        self.repository.add(wrong)
        await self.session.flush()
        return {"id": wrong.id, "status": wrong.status}

    async def apply_review(
        self, child_id: int, question_id: int, is_correct: bool
    ) -> dict | None:
        wrong = await self.repository.get_by_child_question(child_id, question_id)
        if wrong is None:
            return None
        wrong.review_count += 1
        if is_correct and wrong.status == "learning":
            wrong.status = "mastered"
            wrong.mastered_at = utcnow()
        await self.session.flush()
        return {"id": wrong.id, "status": wrong.status}

    async def get_wrong_question(
        self, child_id: int, question_id: int
    ) -> dict | None:
        wrong = await self.repository.get_by_child_question(child_id, question_id)
        if wrong is None:
            return None
        return {"id": wrong.id, "status": wrong.status}

    async def list_recommended_question_ids(
        self, child_id: int, limit: int
    ) -> list[int]:
        if limit <= 0:
            return []
        rows = await self.repository.list_learning(child_id, limit * 2)
        questions = await self.content.get_questions_map([row.question_id for row in rows])
        recommended: list[int] = []
        for row in rows:
            question = questions.get(row.question_id)
            if question is None:
                continue
            allowed = question["status"] == "approved" or (
                question["status"] == "pending"
                and question.get("owner_child_id") == child_id
            )
            if not allowed:
                continue
            recommended.append(row.question_id)
            if len(recommended) >= limit:
                break
        return recommended

    async def list_wrongs_between(
        self,
        child_id: int,
        start_utc,
        end_utc,
    ) -> list[dict]:
        rows = await self.repository.list_between(child_id, start_utc, end_utc)
        return [
            {
                "id": row.id,
                "question_id": row.question_id,
                "knowledge_point_id": row.knowledge_point_id,
                "status": row.status,
                "first_wrong_at": row.first_wrong_at,
                "mastered_at": row.mastered_at,
            }
            for row in rows
        ]
