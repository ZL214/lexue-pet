from datetime import datetime

from sqlalchemy import JSON, Boolean, Enum, String
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin


class AnswerRecord(Base, CreatedAtMixin):
    __tablename__ = "answer_record"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    task_item_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    question_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    attempt_no: Mapped[int] = mapped_column(TINYINT(unsigned=True), default=1)
    answer_text: Mapped[str] = mapped_column(String(500))
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    judge_method: Mapped[str] = mapped_column(
        Enum("standard_answer", "rule", "calculator", name="answer_judge_method"),
        default="standard_answer",
    )
    judge_detail_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    hint_viewed: Mapped[bool] = mapped_column(Boolean, default=False)
    answer_source: Mapped[str] = mapped_column(
        Enum("practice", "review", name="answer_source")
    )
    wrong_question_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))
