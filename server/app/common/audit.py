from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.response import current_request_id


async def write_audit(
    session: AsyncSession,
    *,
    actor_type: str,
    actor_id: int | None,
    action_type: str,
    target_type: str,
    target_id: int | None = None,
    outcome: str = "success",
    detail: dict[str, Any] | None = None,
) -> None:
    await session.execute(
        text(
            """
            INSERT INTO audit_log
              (actor_type, actor_id, action_type, target_type, target_id,
               outcome, request_id, detail_json)
            VALUES
              (:actor_type, :actor_id, :action_type, :target_type, :target_id,
               :outcome, :request_id, :detail)
            """
        ),
        {
            "actor_type": actor_type,
            "actor_id": actor_id,
            "action_type": action_type,
            "target_type": target_type,
            "target_id": target_id,
            "outcome": outcome,
            "request_id": current_request_id() or None,
            "detail": json.dumps(detail, ensure_ascii=False) if detail else None,
        },
    )
