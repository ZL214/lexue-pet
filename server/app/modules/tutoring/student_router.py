from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi import HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.deps import Principal, require_student
from app.core.config import settings
from app.core.response import success
from app.infra.database import get_session

from .schemas import (
    SessionConfirmRequest,
    TranscriptConfirmRequest,
    TutorReplyRequest,
)
from .student_service import StudentTutoringService

router = APIRouter(prefix="/api/v1", tags=["学生-辅导"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
StudentDep = Annotated[Principal, Depends(require_student)]


def get_service(session: SessionDep) -> StudentTutoringService:
    return StudentTutoringService(session)


ServiceDep = Annotated[StudentTutoringService, Depends(get_service)]

_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
_AUDIO_TYPES = {
    "audio/m4a": ".m4a",
    "audio/mp4": ".m4a",
    "audio/aac": ".aac",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
}


def _media_type(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
    }.get(suffix, "application/octet-stream")


async def _read_image(upload: UploadFile) -> tuple[bytes, str]:
    suffix = _IMAGE_TYPES.get(upload.content_type or "")
    if suffix is None:
        raise HTTPException(status_code=415, detail="图片类型不支持")
    data = await upload.read()
    if len(data) > settings.storage.max_image_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="图片超过大小限制")
    return data, suffix


async def _read_audio(upload: UploadFile) -> tuple[bytes, str]:
    suffix = _AUDIO_TYPES.get(upload.content_type or "")
    if suffix is None:
        raise HTTPException(status_code=415, detail="音频类型不支持")
    data = await upload.read()
    if len(data) > settings.storage.max_audio_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="音频超过大小限制")
    return data, suffix


@router.post(
    "/children/{child_id}/tutoring/sessions",
    status_code=201,
    summary="拍照创建辅导会话",
)
async def create_tutoring_session(
    child_id: int,
    principal: StudentDep,
    service: ServiceDep,
    image: UploadFile = File(...),
):
    data, suffix = await _read_image(image)
    return success(
        await service.create_session(
            principal.account_id, child_id, data, suffix
        ),
        status_code=201,
    )


@router.patch(
    "/children/{child_id}/tutoring/sessions/{session_id}/confirm",
    summary="确认题目识别文本",
)
async def confirm_tutoring_session(
    child_id: int,
    session_id: int,
    payload: SessionConfirmRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.confirm_session(
            principal.account_id, child_id, session_id, payload.confirmed_text
        )
    )


@router.get(
    "/children/{child_id}/tutoring/sessions/{session_id}",
    summary="查看辅导会话",
)
async def get_tutoring_session(
    child_id: int,
    session_id: int,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.get_session(principal.account_id, child_id, session_id)
    )


@router.post(
    "/children/{child_id}/tutoring/sessions/{session_id}/student-turns",
    summary="学生文字/语音提问",
)
async def create_student_turn(
    child_id: int,
    session_id: int,
    principal: StudentDep,
    service: ServiceDep,
    ask_type: str = Form(...),
    text: str | None = Form(None),
    audio: UploadFile | None = File(None),
):
    if ask_type not in ("text", "voice"):
        raise HTTPException(status_code=422, detail="ask_type 只支持 text/voice")
    audio_bytes = None
    audio_suffix = None
    if ask_type == "voice":
        if audio is None:
            raise HTTPException(status_code=422, detail="语音提问需要上传 audio")
        audio_bytes, audio_suffix = await _read_audio(audio)
    return success(
        await service.create_student_turn(
            principal.account_id,
            child_id,
            session_id,
            ask_type=ask_type,
            text=text,
            audio_bytes=audio_bytes,
            audio_suffix=audio_suffix,
        )
    )


@router.patch(
    "/children/{child_id}/tutoring/turns/{turn_id}/transcript",
    summary="确认语音转写文本",
)
async def confirm_transcript(
    child_id: int,
    turn_id: int,
    payload: TranscriptConfirmRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    if not payload.confirmed:
        raise HTTPException(status_code=422, detail="需要确认转写文本")
    return success(
        await service.confirm_transcript(
            principal.account_id, child_id, turn_id, payload.transcript_text
        )
    )


@router.post(
    "/children/{child_id}/tutoring/sessions/{session_id}/tutor-replies",
    summary="生成分步提示与语音",
)
async def create_tutor_replies(
    child_id: int,
    session_id: int,
    payload: TutorReplyRequest,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.generate_tutor_replies(
            principal.account_id,
            child_id,
            session_id,
            payload.source_turn_id,
        )
    )


@router.post(
    "/children/{child_id}/tutoring/sessions/{session_id}/end",
    summary="结束辅导会话",
)
async def end_tutoring_session(
    child_id: int,
    session_id: int,
    principal: StudentDep,
    service: ServiceDep,
):
    return success(
        await service.end_session(principal.account_id, child_id, session_id)
    )


@router.get(
    "/children/{child_id}/tutoring/sessions/{session_id}/image",
    summary="读取辅导原图",
)
async def get_tutoring_image(
    child_id: int,
    session_id: int,
    principal: StudentDep,
    service: ServiceDep,
):
    path = await service.get_image_path(
        principal.account_id, child_id, session_id
    )
    return FileResponse(path, media_type=_media_type(path))


@router.get(
    "/children/{child_id}/tutoring/turns/{turn_id}/audio",
    summary="读取学生语音",
)
async def get_turn_audio(
    child_id: int,
    turn_id: int,
    principal: StudentDep,
    service: ServiceDep,
):
    path = await service.get_turn_audio_path(
        principal.account_id, child_id, turn_id, reply=False
    )
    return FileResponse(path, media_type=_media_type(path))


@router.get(
    "/children/{child_id}/tutoring/turns/{turn_id}/reply-audio",
    summary="读取讲解语音",
)
async def get_reply_audio(
    child_id: int,
    turn_id: int,
    principal: StudentDep,
    service: ServiceDep,
):
    path = await service.get_turn_audio_path(
        principal.account_id, child_id, turn_id, reply=True
    )
    return FileResponse(path, media_type=_media_type(path))
