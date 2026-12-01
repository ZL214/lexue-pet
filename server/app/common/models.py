from datetime import datetime

from sqlalchemy import DateTime, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""

    def __repr__(self) -> str:
        cls_name = self.__class__.__name__
        attrs: dict[str, object] = {}
        for key, value in vars(self).items():
            if key.startswith("_"):
                continue
            attrs[key] = value.strftime("%Y-%m-%d %H:%M:%S") if isinstance(value, datetime) else value
        return f"{cls_name}({attrs})"


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP(3)"),
        nullable=False,
    )


class UpdatedAtMixin:
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP(3)"),
        onupdate=func.now(),
        nullable=False,
    )
