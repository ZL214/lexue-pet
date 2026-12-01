from datetime import datetime

from sqlalchemy import JSON, Enum, Integer, String, Text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, LONGTEXT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class KnowledgePoint(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "knowledge_point"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(
        Enum("active", "disabled", name="knowledge_point_status"), default="active"
    )


class KnowledgeMaterial(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "knowledge_material"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    knowledge_point_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(LONGTEXT)
    status: Mapped[str] = mapped_column(
        Enum("draft", "pending", "approved", "disabled", name="knowledge_material_status"),
        default="draft",
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    reviewed_by_admin_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
    index_status: Mapped[str] = mapped_column(
        Enum("pending", "indexed", "failed", name="knowledge_material_index_status"),
        default="pending",
    )
    indexed_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class Question(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "question"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    knowledge_point_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    question_type: Mapped[str] = mapped_column(
        Enum("oral", "choice", "judge", "vertical", "application", name="question_type")
    )
    difficulty: Mapped[int] = mapped_column(TINYINT(unsigned=True), default=3)
    stem: Mapped[str] = mapped_column(Text)
    options_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    standard_answer: Mapped[str] = mapped_column(String(255))
    explanation: Mapped[str] = mapped_column(Text)
    image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    tutoring_only: Mapped[bool] = mapped_column(TINYINT(display_width=1), default=0)
    status: Mapped[str] = mapped_column(
        Enum(
            "draft",
            "pending",
            "approved",
            "offline",
            "rejected",
            "withdrawn",
            name="question_status",
        ),
        default="draft",
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by_admin_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    created_by_parent_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    owner_child_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    reviewed_by_admin_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
