from __future__ import annotations

from app.common.utils import utcnow
from app.core.response import current_request_id
from app.infra.database import AsyncSessionFactory
from app.modules.ops.models import AiCallLog


async def log_ai_call(
    *,
    call_type: str,
    provider: str,
    model: str | None,
    status: str,
    latency_ms: int | None = None,
    child_id: int | None = None,
    tutoring_session_id: int | None = None,
    error_code: str | None = None,
) -> None:
    async with AsyncSessionFactory() as session:
        session.add(
            AiCallLog(
                request_id=current_request_id() or None,
                child_id=child_id,
                tutoring_session_id=tutoring_session_id,
                call_type=call_type,
                provider=provider,
                model=model,
                status=status,
                latency_ms=latency_ms,
                error_code=error_code,
                created_at=utcnow(),
            )
        )
        await session.commit()
