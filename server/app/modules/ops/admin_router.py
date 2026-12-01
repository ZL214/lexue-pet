from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .admin_schemas import FeedbackProcessRequest
from .admin_service import AdminFeedbackService, AdminLogService

router = APIRouter(prefix="/api/v1", tags=["管理后台-运营"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]


def get_feedback_service(session: SessionDep) -> AdminFeedbackService:
    return AdminFeedbackService(session)


def get_log_service(session: SessionDep) -> AdminLogService:
    return AdminLogService(session)


FeedbackServiceDep = Annotated[AdminFeedbackService, Depends(get_feedback_service)]
LogServiceDep = Annotated[AdminLogService, Depends(get_log_service)]


@router.get("/admin/feedback", summary="管理端反馈列表")
async def list_feedback(
    principal: AdminDep,
    service: FeedbackServiceDep,
    status: str | None = Query(None, pattern="^(pending|processed)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(await service.list(status, page, page_size))


@router.post("/admin/feedback/{feedback_id}/process", summary="管理端处理反馈")
async def process_feedback(
    feedback_id: int,
    payload: FeedbackProcessRequest,
    principal: AdminDep,
    service: FeedbackServiceDep,
):
    return success(
        await service.process(principal.account_id, feedback_id, payload.reply_text)
    )


@router.get("/admin/ai-call-logs", summary="管理端 AI 调用日志")
async def list_ai_call_logs(
    principal: AdminDep,
    service: LogServiceDep,
    call_type: str | None = Query(
        None, pattern="^(vlm|ocr|asr|tts|llm|embedding)$"
    ),
    status: str | None = Query(None, pattern="^(success|degraded|failed)$"),
    child_id: int | None = Query(None),
    from_dt: datetime | None = Query(None, alias="from"),
    to_dt: datetime | None = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_ai_logs(
            call_type=call_type,
            status=status,
            child_id=child_id,
            from_dt=from_dt,
            to_dt=to_dt,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/admin/audit-logs", summary="管理端审计日志")
async def list_audit_logs(
    principal: AdminDep,
    service: LogServiceDep,
    actor_type: str | None = Query(
        None, pattern="^(parent|child|admin|system)$"
    ),
    action_type: str | None = Query(None, max_length=50),
    outcome: str | None = Query(None, pattern="^(success|denied|failed)$"),
    from_dt: datetime | None = Query(None, alias="from"),
    to_dt: datetime | None = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return success(
        await service.list_audit_logs(
            actor_type=actor_type,
            action_type=action_type,
            outcome=outcome,
            from_dt=from_dt,
            to_dt=to_dt,
            page=page,
            page_size=page_size,
        )
    )
