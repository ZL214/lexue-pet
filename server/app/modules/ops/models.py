from datetime import datetime
from typing import Any

from sqlalchemy import Enum, JSON, String, Text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, INTEGER
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class Feedback(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    parent_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    target_type: Mapped[str] = mapped_column(
        Enum("question", "tutoring", "other", name="feedback_target_type")
    )
    question_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    tutoring_session_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), nullable=True
    )
    content: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        Enum("pending", "processed", name="feedback_status"), default="pending"
    )
    reply_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    handled_by_admin_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), nullable=True
    )
    handled_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class AiCallLog(Base, CreatedAtMixin):
    __tablename__ = "ai_call_log"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    child_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    tutoring_session_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), nullable=True
    )
    call_type: Mapped[str] = mapped_column(
        Enum("vlm", "ocr", "asr", "tts", "llm", "embedding", name="ai_call_type")
    )
    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("success", "degraded", "failed", name="ai_call_status")
    )
    latency_ms: Mapped[int | None] = mapped_column(INTEGER(unsigned=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(50), nullable=True)


class AuditLog(Base, CreatedAtMixin):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    actor_type: Mapped[str] = mapped_column(
        Enum("parent", "child", "admin", "system", name="audit_actor_type")
    )
    actor_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    action_type: Mapped[str] = mapped_column(String(50))
    target_type: Mapped[str] = mapped_column(String(30))
    target_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    outcome: Mapped[str] = mapped_column(
        Enum("success", "denied", "failed", name="audit_outcome")
    )
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detail_json: Mapped[Any | None] = mapped_column(JSON, nullable=True)

