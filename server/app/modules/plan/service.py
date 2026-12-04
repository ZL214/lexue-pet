import random
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import shanghai_today, utcnow
from app.core.exceptions import ForbiddenError, NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService

from .exceptions import (
    QuestionPoolInsufficient,
    TaskAlreadyStarted,
    TaskNotGenerated,
    TaskTemplateRequired,
)
from .models import DailyTask, TaskItem, TaskTemplate
from .repository import DailyTaskRepository, TaskItemRepository, TaskTemplateRepository


class PlanService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.templates = TaskTemplateRepository(session)
        self.tasks = DailyTaskRepository(session)
        self.items = TaskItemRepository(session)

    # ---------- 任务模板 ----------
    async def get_template(self, parent_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.apply_pending_template(child_id)
        template = await self.templates.get_by_child(child_id)
        if template is None:
            raise TaskTemplateRequired()
        knowledge_point_ids = await self.templates.list_knowledge_point_ids(template.id)
        result = {
            "practice_count": template.practice_count,
            "review_count": template.review_count,
            "knowledge_point_ids": [str(kp_id) for kp_id in knowledge_point_ids],
            "updated_at": template.updated_at,
            "pending": None,
        }
        if template.pending_effective_date is not None:
            result["pending"] = {
                "practice_count": template.pending_practice_count,
                "review_count": template.pending_review_count,
                "knowledge_point_ids": [
                    str(kp_id) for kp_id in (template.pending_knowledge_point_ids or [])
                ],
                "effective_date": template.pending_effective_date,
            }
        return result

    async def put_template(
        self,
        parent_id: int,
        child_id: int,
        practice_count: int,
        review_count: int,
        knowledge_point_ids: list[int],
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.content.require_active_knowledge_points(knowledge_point_ids)

        template = await self.templates.get_by_child(child_id)
        if template is None:
            template = TaskTemplate(
                child_id=child_id,
                practice_count=practice_count,
                review_count=review_count,
            )
            self.templates.add(template)
            await self.session.flush()
            await self.templates.replace_knowledge_points(
                template.id, knowledge_point_ids
            )
            await self.session.commit()
            return await self.get_template(parent_id, child_id)

        # 已有模板：本次修改次日生效，当天任务仍沿用原模板
        template.pending_practice_count = practice_count
        template.pending_review_count = review_count
        template.pending_knowledge_point_ids = list(knowledge_point_ids)
        template.pending_effective_date = shanghai_today() + timedelta(days=1)
        template.pending_updated_at = utcnow()
        await self.session.commit()
        return await self.get_template(parent_id, child_id)

    async def apply_pending_template(self, child_id: int) -> None:
        """把已到生效日的待生效模板提升为当前模板。"""
        template = await self.templates.get_by_child(child_id)
        if template is None or template.pending_effective_date is None:
            return
        if template.pending_effective_date > shanghai_today():
            return
        if template.pending_practice_count is not None:
            template.practice_count = template.pending_practice_count
        if template.pending_review_count is not None:
            template.review_count = template.pending_review_count
        if template.pending_knowledge_point_ids:
            await self.templates.replace_knowledge_points(
                template.id,
                [int(item) for item in template.pending_knowledge_point_ids],
            )
        template.pending_practice_count = None
        template.pending_review_count = None
        template.pending_knowledge_point_ids = None
        template.pending_effective_date = None
        template.pending_updated_at = None
        await self.session.commit()

    # ---------- 今日任务 ----------
    async def open_today(self, parent_id: int, child_id: int) -> tuple[dict, bool]:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.expire_stale_tasks(child_id)
        await self.apply_pending_template(child_id)
        today = shanghai_today()
        existing = await self.tasks.get_by_child_date(child_id, today)
        if existing is not None:
            return await self.task_detail(existing), False

        template = await self.templates.get_by_child(child_id)
        if template is None:
            raise TaskTemplateRequired()

        try:
            task = await self._create_task(child_id, template, today)
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            existing = await self.tasks.get_by_child_date(child_id, today)
            if existing is not None:
                return await self.task_detail(existing), False
            raise
        return await self.task_detail(task), True

    async def get_today(self, parent_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.expire_stale_tasks(child_id)
        task = await self.tasks.get_by_child_date(child_id, shanghai_today())
        if task is None:
            raise TaskNotGenerated()
        return await self.task_detail(task)

    async def expire_stale_tasks(self, child_id: int) -> list[int]:
        """把孩子此前日期未完成的任务标记为已清零（expired），返回受影响的任务 ID。

        BR-04：未完成任务次日清零、不补发奖励。采用懒更新，在打开/查看今日任务时触发。
        """
        stale_ids = await self.tasks.list_stale_ids(child_id, shanghai_today())
        if not stale_ids:
            return []
        await self.tasks.mark_expired(stale_ids)
        await self.session.commit()
        return stale_ids

    async def expire_task_if_stale(self, task_id: int) -> bool:
        """单个任务是否已跨天：跨天则标记 expired 并返回 True。"""
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            return False
        if task.task_date >= shanghai_today():
            return False
        if task.status not in ("not_started", "in_progress"):
            return False
        await self.tasks.mark_expired([task.id])
        await self.session.commit()
        return True

    async def rebuild_today(self, parent_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        await self.apply_pending_template(child_id)
        task = await self.tasks.get_by_child_date(child_id, shanghai_today())
        if task is None:
            raise TaskNotGenerated()
        if task.status != "not_started":
            raise TaskAlreadyStarted()

        from app.modules.grading.service import GradingService

        if await GradingService(self.session).has_answers_for_task(task.id):
            raise TaskAlreadyStarted()

        template = await self.templates.get_by_child(child_id)
        if template is None:
            raise TaskTemplateRequired()

        practice_ids, review_ids = await self._build_question_plan(child_id, template)
        await self.items.delete_by_task(task.id)
        task.practice_count = len(practice_ids)
        task.review_count = len(review_ids)
        task.status = "not_started"
        task.base_reward_status = "none"
        task.extra_reward_status = "none"
        task.completed_at = None
        await self._insert_items(task.id, practice_ids, review_ids)
        await self.session.commit()
        return await self.task_detail(task)

    async def _create_task(self, child_id: int, template: TaskTemplate, today) -> DailyTask:
        practice_ids, review_ids = await self._build_question_plan(child_id, template)
        task = DailyTask(
            child_id=child_id,
            task_date=today,
            status="not_started",
            practice_count=len(practice_ids),
            review_count=len(review_ids),
            base_reward_status="none",
            extra_reward_status="none",
            generated_at=utcnow(),
        )
        self.tasks.add(task)
        await self.session.flush()
        await self._insert_items(task.id, practice_ids, review_ids)
        return task

    async def _build_question_plan(
        self, child_id: int, template: TaskTemplate
    ) -> tuple[list[int], list[int]]:
        knowledge_point_ids = await self.templates.list_knowledge_point_ids(template.id)
        candidate_ids = await self.content.get_active_question_ids(
            knowledge_point_ids, child_id
        )
        # TSK-08 / BR-03：题量不足时报错，不静默缩量（复习题不足允许减少）
        if len(candidate_ids) < template.practice_count:
            raise QuestionPoolInsufficient(
                f"当前范围内可用题目 {len(candidate_ids)} 道，少于计划的 {template.practice_count} 道"
            )
        practice_ids = random.sample(candidate_ids, template.practice_count)

        from app.modules.wrongbook.service import WrongbookService

        wrongbook = WrongbookService(self.session)
        recommended = await wrongbook.list_recommended_question_ids(
            child_id, template.review_count + len(practice_ids)
        )
        review_ids = [qid for qid in recommended if qid not in set(practice_ids)][
            : template.review_count
        ]

        if not practice_ids and not review_ids:
            raise QuestionPoolInsufficient()
        return practice_ids, review_ids

    async def _insert_items(
        self, task_id: int, practice_ids: list[int], review_ids: list[int]
    ) -> None:
        items: list[TaskItem] = []
        seq = 1
        for question_id in practice_ids:
            items.append(
                TaskItem(
                    daily_task_id=task_id,
                    item_type="practice",
                    item_seq=seq,
                    question_id=question_id,
                )
            )
            seq += 1
        for question_id in review_ids:
            items.append(
                TaskItem(
                    daily_task_id=task_id,
                    item_type="review",
                    item_seq=seq,
                    question_id=question_id,
                )
            )
            seq += 1
        self.items.add_all(items)
        await self.session.flush()

    # ---------- 任务详情 ----------
    async def task_detail(self, task: DailyTask) -> dict:
        items = await self.items.list_by_task(task.id)
        questions = await self.content.get_questions_map([item.question_id for item in items])

        from app.modules.pet.service import PetService

        pet_name = await PetService(self.session).name_for_child(task.child_id)

        serialized_items = []
        for item in items:
            question = questions.get(item.question_id)
            is_parent_pending = bool(
                question
                and question["status"] == "pending"
                and question.get("created_by_parent_id") is not None
                and question.get("owner_child_id") == task.child_id
            )
            serialized_items.append(
                {
                    "id": str(item.id),
                    "item_type": item.item_type,
                    "item_seq": item.item_seq,
                    "status": item.status,
                    "question": {
                        "id": str(question["id"]),
                        "question_type": question["question_type"],
                        "difficulty": question["difficulty"],
                        "stem": question["stem"],
                        "options": question["options"],
                        "source": (
                            "parent"
                            if question.get("created_by_parent_id")
                            else "generated"
                            if question.get("created_by_admin_id") is None
                            else "admin"
                        ),
                        "is_parent_pending": is_parent_pending,
                        "tutoring_available": question["status"] == "approved",
                    }
                    if question
                    else None,
                }
            )

        completed_count = sum(
            1 for item in items if item.status in ("completed", "skipped")
        )
        total_count = len(items)
        return {
            "task": {
                "id": str(task.id),
                "task_date": task.task_date,
                "status": task.status,
                "practice_count": task.practice_count,
                "review_count": task.review_count,
                "completed_count": completed_count,
                "total_count": total_count,
                "estimated_minutes": total_count * 2,
                "base_reward_status": task.base_reward_status,
                "extra_reward_status": task.extra_reward_status,
                "completed_at": task.completed_at,
                "pet_name": pet_name,
                "items": serialized_items,
            }
        }

    # ---------- 供判分模块调用 ----------
    async def get_item_context(self, child_id: int, task_item_id: int) -> dict:
        item = await self.items.get_by_id(task_item_id)
        if item is None:
            raise NotFoundError("任务项不存在")
        task = await self.tasks.get_by_id(item.daily_task_id)
        if task is None:
            raise NotFoundError("任务不存在")
        if task.child_id != child_id:
            raise ForbiddenError("不能作答其他孩子的任务")
        return {
            "item_id": item.id,
            "task_id": task.id,
            "question_id": item.question_id,
            "item_type": item.item_type,
            "item_status": item.status,
            "task_status": task.status,
            "task_date": task.task_date,
        }

    async def mark_item_completed(self, task_id: int, item_id: int) -> dict:
        item = await self.items.get_by_id(item_id)
        if item is None:
            raise NotFoundError("任务项不存在")
        if item.status == "pending":
            item.status = "completed"

        task = await self.tasks.get_by_id(task_id)
        if task is None:
            raise NotFoundError("任务不存在")

        items = await self.items.list_by_task(task_id)
        total_count = len(items)
        completed_count = sum(
            1 for each in items if each.status in ("completed", "skipped")
        )

        if total_count > 0 and completed_count == total_count:
            if task.status != "completed":
                task.status = "completed"
                task.completed_at = task.completed_at or utcnow()
        elif task.status == "not_started":
            task.status = "in_progress"

        if task.status == "completed" and task.base_reward_status == "none":
            task.base_reward_status = "claimable"

        await self.session.flush()
        return await self.get_task_state(task_id)

    async def set_reward_eligibility(
        self, task_id: int, base_status: str, extra_status: str
    ) -> dict:
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            raise NotFoundError("任务不存在")
        if task.status == "completed":
            if base_status == "claimable" and task.base_reward_status == "none":
                task.base_reward_status = "claimable"
            if extra_status in ("claimable", "none") and task.extra_reward_status == "none":
                task.extra_reward_status = extra_status
        await self.session.flush()
        return await self.get_task_state(task_id)

    async def get_task_state(self, task_id: int) -> dict:
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            raise NotFoundError("任务不存在")
        items = await self.items.list_by_task(task_id)
        return {
            "completed_count": sum(
                1 for item in items if item.status in ("completed", "skipped")
            ),
            "total_count": len(items),
            "status": task.status,
            "base_reward_status": task.base_reward_status,
            "extra_reward_status": task.extra_reward_status,
        }

    async def get_practice_item_ids(self, task_id: int) -> list[int]:
        items = await self.items.list_by_task(task_id)
        return [item.id for item in items if item.item_type == "practice"]

    async def get_item_ids(self, task_id: int) -> list[int]:
        items = await self.items.list_by_task(task_id)
        return [item.id for item in items]

    async def get_today_counts(self, child_id: int) -> dict:
        task = await self.tasks.get_by_child_date(child_id, shanghai_today())
        if task is None:
            return {"completed": 0, "total": 0, "status": None}
        items = await self.items.list_by_task(task.id)
        return {
            "completed": sum(
                1 for item in items if item.status in ("completed", "skipped")
            ),
            "total": len(items),
            "status": task.status,
        }

    async def list_tasks_between(
        self, child_id: int, start_date=None, end_date=None
    ) -> list[dict]:
        tasks = await self.tasks.list_between(child_id, start_date, end_date)
        return [
            {
                "id": task.id,
                "task_date": task.task_date,
                "status": task.status,
                "practice_count": task.practice_count,
                "review_count": task.review_count,
                "generated_at": task.generated_at,
                "completed_at": task.completed_at,
            }
            for task in tasks
        ]

    async def count_completed_tasks(self, child_id: int) -> int:
        return await self.tasks.count_completed(child_id)

    async def skip_question_items(self, question_id: int, child_id: int) -> list[int]:
        """题目被驳回/撤回后，把该孩子尚未作答的任务项跳过并重算任务。"""
        items = await self.items.list_pending_by_question_child(question_id, child_id)
        task_ids = sorted({item.daily_task_id for item in items})
        for item in items:
            item.status = "skipped"
        await self.session.flush()
        for task_id in task_ids:
            await self.recompute_task(task_id)
        return task_ids

    async def skip_question_items_for_all(self, question_id: int) -> list[int]:
        """题目下架后，把所有孩子尚未作答的该题任务项跳过并重算任务。"""
        items = await self.items.list_pending_by_question(question_id)
        task_ids = sorted({item.daily_task_id for item in items})
        for item in items:
            item.status = "skipped"
        await self.session.flush()
        for task_id in task_ids:
            await self.recompute_task(task_id)
        return task_ids

    async def recompute_task(self, task_id: int) -> None:
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            return
        if task.status == "expired":
            return
        items = await self.items.list_by_task(task_id)
        total_count = len(items)
        completed_count = sum(
            1 for item in items if item.status in ("completed", "skipped")
        )
        if total_count > 0 and completed_count == total_count:
            if task.status != "completed":
                task.status = "completed"
                task.completed_at = task.completed_at or utcnow()
            if task.base_reward_status == "none":
                task.base_reward_status = "claimable"
            if task.extra_reward_status == "none":
                from app.modules.grading.service import GradingService
                from app.modules.rewards.config_service import RuleConfigService

                accuracy = await GradingService(self.session).compute_first_accuracy(task_id)
                threshold = await RuleConfigService(self.session).get_number(
                    "reward.extra_tier_b_threshold", 0.7
                )
                task.extra_reward_status = (
                    "claimable" if accuracy >= threshold else "none"
                )
        elif task.status == "not_started" and any(
            item.status != "pending" for item in items
        ):
            task.status = "in_progress"
        await self.session.flush()

    async def get_task_state_for_child(self, child_id: int, task_id: int) -> dict:
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            raise NotFoundError("任务不存在")
        if task.child_id != child_id:
            raise ForbiddenError("不能操作其他孩子的任务")
        state = await self.get_task_state(task_id)
        state["id"] = task.id
        state["task_date"] = task.task_date
        return state

    async def mark_reward_claimed(self, task_id: int, reward_type: str) -> dict:
        task = await self.tasks.get_by_id(task_id)
        if task is None:
            raise NotFoundError("任务不存在")
        if reward_type == "basic":
            task.base_reward_status = "claimed"
        else:
            task.extra_reward_status = "claimed"
        await self.session.flush()
        return await self.get_task_state(task_id)
