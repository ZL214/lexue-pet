from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_admin
from app.core.response import success
from app.infra.database import get_session

from .service import TutoringService

router = APIRouter(prefix="/api/v1", tags=["管理后台-辅导"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[Principal, Depends(require_admin)]


def get_service(session: SessionDep) -> TutoringService:
    return TutoringService(session)


ServiceDep = Annotated[TutoringService, Depends(get_service)]


@router.get(
    "/admin/tutoring-sessions/{session_id}",
    summary="管理端查看辅导会话完整文本",
)
async def get_tutoring_session(
    session_id: int, principal: AdminDep, service: ServiceDep
):
    return success(await service.get_admin_detail(session_id))
