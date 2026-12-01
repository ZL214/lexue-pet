from datetime import datetime

from sqlalchemy import Enum, String, text
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreatedAtMixin, UpdatedAtMixin


class AdminUser(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "admin_user"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(
        Enum("active", "disabled", name="admin_user_status"), default="active"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class ParentAccount(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "parent_account"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    openid: Mapped[str] = mapped_column(String(64), unique=True)
    unionid: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pin_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pin_failed_count: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), default=0, server_default=text("0")
    )
    pin_locked_until: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("active", "disabled", name="parent_account_status"), default="active"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=3), nullable=True)


class ChildProfile(Base, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "child_profile"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    parent_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    nickname: Mapped[str] = mapped_column(String(50))
    grade: Mapped[str] = mapped_column(String(10), default="二年级", server_default="二年级")
    subject: Mapped[str] = mapped_column(String(10), default="数学", server_default="数学")
    status: Mapped[str] = mapped_column(
        Enum("active", "archived", name="child_profile_status"), default="active"
    )


class ConsentRecord(Base, CreatedAtMixin):
    __tablename__ = "consent_record"

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    parent_id: Mapped[int] = mapped_column(BIGINT(unsigned=True), index=True)
    consent_version: Mapped[str] = mapped_column(String(20))
    agreed_at: Mapped[datetime] = mapped_column(DATETIME(fsp=3))
