from datetime import date, datetime

from sqlalchemy import JSON, Date, Enum
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, SMALLINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class TaskTemplate(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "task_template"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), unique=True)
    practice_count: Mapped[int] = mapped_column(TINYINT(unsigned=True))
    review_count: Mapped[int] = mapped_column(TINYINT(unsigned=True), default=0)
    # 次日生效：家长修改模板后先写入 pending_*，到 pending_effective_date 当天提升为生效值
    pending_practice_count: Mapped[int | None] = mapped_column(
        TINYINT(unsigned=True), nullable=True
    )
    pending_review_count: Mapped[int | None] = mapped_column(
        TINYINT(unsigned=True), nullable=True
    )
    pending_knowledge_point_ids: Mapped[list | None] = mapped_column(
        JSON, nullable=True
    )
    pending_effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    pending_updated_at: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3), nullable=True
    )


class TaskTemplateKnowledgePoint(Base, CreatedAtMixin):
    __tablename__ = "task_template_knowledge_point"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    knowledge_point_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)


class DailyTask(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "daily_task"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    task_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(
        Enum("not_started", "in_progress", "completed", "expired", name="daily_task_status"),
        default="not_started",
    )
    practice_count: Mapped[int] = mapped_column(TINYINT(unsigned=True))
    review_count: Mapped[int] = mapped_column(TINYINT(unsigned=True), default=0)
    base_reward_status: Mapped[str] = mapped_column(
        Enum("none", "claimable", "claimed", name="base_reward_status"), default="none"
    )
    extra_reward_status: Mapped[str] = mapped_column(
        Enum("none", "claimable", "claimed", name="extra_reward_status"), default="none"
    )
    generated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))
    completed_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class TaskItem(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "task_item"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    daily_task_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    item_type: Mapped[str] = mapped_column(Enum("practice", "review", name="task_item_type"))
    item_seq: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    question_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "completed", "skipped", name="task_item_status"), default="pending"
    )
