from datetime import datetime
from typing import Any

from sqlalchemy import Enum, JSON, String, Text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, SMALLINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class TutoringSession(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "tutoring_session"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    question_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    knowledge_point_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    match_type: Mapped[str] = mapped_column(
        Enum("question", "knowledge_point", "none", name="tutoring_match_type"),
        default="none",
    )
    original_image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    recognized_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    recognized_json: Mapped[Any | None] = mapped_column(JSON, nullable=True)
    confirmed_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("active", "ended", name="tutoring_session_status"), default="active"
    )
    is_degraded: Mapped[bool] = mapped_column(TINYINT(1), default=0)
    degrade_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    media_purged_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))
    ended_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class TutoringTurn(Base, CreatedAtMixin):
    __tablename__ = "tutoring_turn"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    turn_no: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    speaker: Mapped[str] = mapped_column(Enum("student", "tutor", name="tutoring_speaker"))
    ask_type: Mapped[str | None] = mapped_column(
        Enum("voice", "text", name="tutoring_ask_type"), nullable=True
    )
    audio_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    transcript_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript_confirmed: Mapped[bool] = mapped_column(TINYINT(1), default=0)
    content_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    step_no: Mapped[int | None] = mapped_column(TINYINT(unsigned=True), nullable=True)
    reply_audio_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_degraded: Mapped[bool] = mapped_column(TINYINT(1), default=0)
    media_purged_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
