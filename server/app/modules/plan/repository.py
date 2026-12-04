from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .models import DailyTask, TaskItem, TaskTemplate, TaskTemplateKnowledgePoint


class TaskTemplateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_child(self, child_id: int) -> TaskTemplate | None:
        return await self.session.scalar(
            select(TaskTemplate).where(TaskTemplate.child_id == child_id)
        )

    def add(self, template: TaskTemplate) -> None:
        self.session.add(template)

    async def list_knowledge_point_ids(self, template_id: int) -> list[int]:
        result = await self.session.scalars(
            select(TaskTemplateKnowledgePoint.knowledge_point_id).where(
                TaskTemplateKnowledgePoint.template_id == template_id
            )
        )
        return list(result.all())

    async def replace_knowledge_points(self, template_id: int, knowledge_point_ids: list[int]) -> None:
        await self.session.execute(
            delete(TaskTemplateKnowledgePoint).where(
                TaskTemplateKnowledgePoint.template_id == template_id
            )
        )
        self.session.add_all(
            [
                TaskTemplateKnowledgePoint(
                    template_id=template_id,
                    knowledge_point_id=knowledge_point_id,
                )
                for knowledge_point_id in knowledge_point_ids
            ]
        )


class DailyTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_child_date(self, child_id: int, task_date) -> DailyTask | None:
        return await self.session.scalar(
            select(DailyTask).where(
                DailyTask.child_id == child_id,
                DailyTask.task_date == task_date,
            )
        )

    async def get_by_id(self, task_id: int) -> DailyTask | None:
        return await self.session.scalar(select(DailyTask).where(DailyTask.id == task_id))

    async def list_stale_ids(self, child_id: int, today) -> list[int]:
        result = await self.session.scalars(
            select(DailyTask.id).where(
                DailyTask.child_id == child_id,
                DailyTask.task_date < today,
                DailyTask.status.in_(("not_started", "in_progress")),
            )
        )
        return list(result.all())

    async def mark_expired(self, task_ids: list[int]) -> int:
        if not task_ids:
            return 0
        result = await self.session.execute(
            update(DailyTask)
            .where(DailyTask.id.in_(task_ids))
            .values(status="expired")
        )
        return int(result.rowcount or 0)

    async def count_completed(self, child_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(DailyTask)
            .where(DailyTask.child_id == child_id, DailyTask.status == "completed")
        )
        return int(count or 0)

    async def list_between(self, child_id: int, start_date, end_date) -> list[DailyTask]:
        stmt = select(DailyTask).where(DailyTask.child_id == child_id)
        if start_date is not None:
            stmt = stmt.where(DailyTask.task_date >= start_date)
        if end_date is not None:
            stmt = stmt.where(DailyTask.task_date <= end_date)
        result = await self.session.scalars(
            stmt.order_by(DailyTask.task_date.desc(), DailyTask.id.desc())
        )
        return list(result.all())

    def add(self, task: DailyTask) -> None:
        self.session.add(task)


class TaskItemRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_task(self, task_id: int) -> list[TaskItem]:
        result = await self.session.scalars(
            select(TaskItem)
            .where(TaskItem.daily_task_id == task_id)
            .order_by(TaskItem.item_seq.asc())
        )
        return list(result.all())

    async def get_by_id(self, item_id: int) -> TaskItem | None:
        return await self.session.scalar(select(TaskItem).where(TaskItem.id == item_id))

    async def list_pending_by_question_child(
        self, question_id: int, child_id: int
    ) -> list[TaskItem]:
        result = await self.session.scalars(
            select(TaskItem)
            .join(DailyTask, DailyTask.id == TaskItem.daily_task_id)
            .where(
                DailyTask.child_id == child_id,
                TaskItem.question_id == question_id,
                TaskItem.status == "pending",
            )
        )
        return list(result.all())

    async def list_pending_by_question(self, question_id: int) -> list[TaskItem]:
        result = await self.session.scalars(
            select(TaskItem).where(
                TaskItem.question_id == question_id,
                TaskItem.status == "pending",
            )
        )
        return list(result.all())

    async def delete_by_task(self, task_id: int) -> None:
        await self.session.execute(delete(TaskItem).where(TaskItem.daily_task_id == task_id))

    def add_all(self, items: list[TaskItem]) -> None:
        self.session.add_all(items)
