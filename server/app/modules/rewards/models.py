from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Enum, Integer, String
from sqlalchemy.dialects.mysql import BIGINT, DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class RuleConfig(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "rule_config"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    config_group: Mapped[str] = mapped_column(String(30), index=True)
    config_key: Mapped[str] = mapped_column(String(64), unique=True)
    config_value: Mapped[Any] = mapped_column(JSON)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    updated_by_admin_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)


class PointLedger(Base, CreatedAtMixin):
    __tablename__ = "point_ledger"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    change_amount: Mapped[int] = mapped_column(Integer)
    balance_after: Mapped[int] = mapped_column(Integer)
    source_type: Mapped[str] = mapped_column(
        Enum(
            "base_reward",
            "extra_reward",
            "badge",
            "feed",
            "skin",
            "adjustment",
            name="point_ledger_source_type",
        )
    )
    ref_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    ref_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True)
    note: Mapped[str] = mapped_column(String(255))
