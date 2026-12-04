from datetime import datetime

from sqlalchemy import JSON, Enum, String
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, INTEGER, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class PetSkin(Base, CreatedAtMixin, UpdatedAtMixin):
    """宠物外观（配饰）：asset_path 存配饰素材路径，留空表示不戴配饰。"""

    __tablename__ = "pet_skin"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(50))
    asset_path: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(
        Enum("active", "disabled", name="pet_skin_status"), default="active"
    )
    sort_order: Mapped[int] = mapped_column(INTEGER, default=0)


class PetStageAsset(Base, CreatedAtMixin, UpdatedAtMixin):
    """宠物各成长阶段的形象素材；一只宠物形象，故以 stage 唯一。"""

    __tablename__ = "pet_stage_asset"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    stage: Mapped[int] = mapped_column(TINYINT(unsigned=True), unique=True)
    asset_path: Mapped[str] = mapped_column(String(512))


class Pet(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "pet"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), unique=True)
    pet_skin_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    name: Mapped[str] = mapped_column(String(50))
    growth_value: Mapped[int] = mapped_column(INTEGER(unsigned=True), default=0)
    stage: Mapped[int] = mapped_column(TINYINT(unsigned=True), default=1)
    adopted_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))


class PetActionLog(Base, CreatedAtMixin):
    __tablename__ = "pet_action_log"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    pet_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    action_type: Mapped[str] = mapped_column(
        Enum("feed", "touch", "skin", name="pet_action_type")
    )
    points_spent: Mapped[int] = mapped_column(INTEGER(unsigned=True), default=0)
    growth_delta: Mapped[int] = mapped_column(INTEGER(unsigned=True), default=0)


class BadgeDef(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "badge_def"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(50))
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    condition_json: Mapped[dict] = mapped_column(JSON)
    reward_points: Mapped[int] = mapped_column(INTEGER(unsigned=True), default=0)
    icon_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("active", "disabled", name="badge_def_status"), default="active"
    )
    sort_order: Mapped[int] = mapped_column(INTEGER, default=0)


class ChildBadge(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "child_badge"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    child_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    badge_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    status: Mapped[str] = mapped_column(
        Enum("claimable", "claimed", name="child_badge_status"), default="claimable"
    )
    claimed_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
