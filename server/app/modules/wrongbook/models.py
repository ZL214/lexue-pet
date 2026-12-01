from datetime import datetime

from sqlalchemy import Enum, Integer
from sqlalchemy.dialects.mysql import BIGINT, DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class WrongQuestion(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "wrong_question"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    question_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    knowledge_point_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    first_answer_record_id: Mapped[int] = mapped_column(BIGINT(unsigned=True))
    status: Mapped[str] = mapped_column(
        Enum("learning", "mastered", name="wrong_question_status"), default="learning"
    )
    first_wrong_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))
    mastered_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
