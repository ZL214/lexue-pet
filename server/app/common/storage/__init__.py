from __future__ import annotations

import uuid
from pathlib import Path

from app.core.config import settings
from app.core.exceptions import BadRequestError


def _root() -> Path:
    root = settings.storage.root_path
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_bytes(data: bytes, *, child_id: int, kind: str, suffix: str) -> str:
    safe_suffix = suffix if suffix.startswith(".") else f".{suffix}"
    filename = f"{uuid.uuid4().hex}{safe_suffix}"
    relative = Path("tutoring") / str(child_id) / kind / filename
    target = _root() / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return relative.as_posix()


def new_path(*, child_id: int, kind: str, suffix: str) -> tuple[str, Path]:
    safe_suffix = suffix if suffix.startswith(".") else f".{suffix}"
    relative = Path("tutoring") / str(child_id) / kind / f"{uuid.uuid4().hex}{safe_suffix}"
    target = _root() / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    return relative.as_posix(), target


def resolve(relative_path: str) -> Path:
    root = _root().resolve()
    target = (root / relative_path).resolve()
    if root not in target.parents and target != root:
        raise BadRequestError("非法媒体路径")
    return target


def delete(relative_path: str | None) -> None:
    if not relative_path:
        return
    try:
        resolve(relative_path).unlink(missing_ok=True)
    except (OSError, BadRequestError):
        pass
