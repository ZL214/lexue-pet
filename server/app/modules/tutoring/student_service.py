from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import AIUnavailable
from app.agents.call_log import log_ai_call
from app.agents.math_tutor import generate_step_hints
from app.agents.milvus import search_materials
from app.agents.providers import (
    recognize_math_image,
    synthesize_speech,
    text_llm_model,
    text_llm_provider,
    transcribe_audio,
    tts_available,
    tts_model,
    tts_provider,
    vlm_model,
    vlm_provider,
)
from app.common.media import probe_audio_seconds
from app.common.storage import delete, new_path, resolve, save_bytes
from app.common.utils import shanghai_today, utcnow
from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService
from app.modules.rewards.config_service import RuleConfigService
from app.modules.rewards.repository import shanghai_day_bounds_utc

from .exceptions import (
    AudioTooLong,
    DailyTutoringLimitReached,
    FollowUpLimitReached,
    MultipleQuestionsDetected,
    SessionEnded,
    TranscriptUnconfirmed,
)
from .models import TutoringSession, TutoringTurn
from .repository import TutoringRepository

_KP_KEYWORDS = (
    ("mul", ("×", "÷", "乘", "除", "口诀")),
    ("add100", ("+", "−", "-", "加", "减", "进位", "借位")),
    ("length", ("厘米", "米", "长度")),
    ("time", ("时", "分", "钟", "点")),
)


def _snippet(value: str | None, limit: int) -> str | None:
    if not value:
        return None
    text = " ".join(value.split())
    return text if len(text) <= limit else f"{text[:limit]}…"


class StudentTutoringService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = TutoringRepository(session)
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.config = RuleConfigService(session)

    # ---------- 会话 ----------
    async def create_session(
        self,
        account_id: int,
        child_id: int,
        image_bytes: bytes,
        suffix: str,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        relative = save_bytes(
            image_bytes, child_id=child_id, kind="session_image", suffix=suffix
        )
        started = time.monotonic()
        try:
            recognition = await asyncio.to_thread(
                recognize_math_image, resolve(relative)
            )
        except AIUnavailable as exc:
            await log_ai_call(
                call_type="vlm",
                provider=vlm_provider(),
                model=vlm_model(),
                status="failed",
                latency_ms=_elapsed_ms(started),
                child_id=child_id,
                error_code=exc.code,
            )
            delete(relative)
            raise
        await log_ai_call(
            call_type="vlm",
            provider=vlm_provider(),
            model=vlm_model(),
            status="success",
            latency_ms=_elapsed_ms(started),
            child_id=child_id,
        )

        if "multiple_questions" in (recognition.get("uncertain_fields") or []):
            delete(relative)
            raise MultipleQuestionsDetected()

        tutoring_session = TutoringSession(
            child_id=child_id,
            question_id=None,
            knowledge_point_id=None,
            match_type="none",
            original_image_path=relative,
            recognized_text=recognition.get("stem") or None,
            recognized_json=recognition,
            confirmed_text=None,
            status="active",
            is_degraded=0,
            degrade_reason=None,
            media_purged_at=None,
            started_at=utcnow(),
            ended_at=None,
        )
        self.session.add(tutoring_session)
        await self.session.commit()
        return self._serialize_session(tutoring_session, [])

    async def confirm_session(
        self, account_id: int, child_id: int, session_id: int, confirmed_text: str
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        self._require_active(tutoring_session)
        tutoring_session.confirmed_text = confirmed_text

        question = await self.content.find_question_by_stem(confirmed_text)
        if question is not None:
            tutoring_session.match_type = "question"
            tutoring_session.question_id = question["id"]
            tutoring_session.knowledge_point_id = question["knowledge_point_id"]
        else:
            knowledge_point_id = await self._infer_knowledge_point(confirmed_text)
            tutoring_session.question_id = None
            tutoring_session.knowledge_point_id = knowledge_point_id
            tutoring_session.match_type = (
                "knowledge_point" if knowledge_point_id else "none"
            )
        await self.session.commit()
        return {
            "session_id": str(tutoring_session.id),
            "confirmed_text": tutoring_session.confirmed_text,
            "match_type": tutoring_session.match_type,
            "question_id": str(tutoring_session.question_id)
            if tutoring_session.question_id
            else None,
            "knowledge_point_id": str(tutoring_session.knowledge_point_id)
            if tutoring_session.knowledge_point_id
            else None,
            "question": (
                {"id": str(question["id"]), "stem": question["stem"]}
                if question
                else None
            ),
        }

    async def get_session(
        self, account_id: int, child_id: int, session_id: int
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        turns = await self.repository.list_turns(session_id)
        session_data = self._serialize_session(tutoring_session, [])
        return {
            "session": session_data,
            "turns": [
                self._serialize_turn(turn, child_id) for turn in turns
            ],
        }

    async def end_session(
        self, account_id: int, child_id: int, session_id: int
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        if tutoring_session.status != "ended":
            tutoring_session.status = "ended"
            tutoring_session.ended_at = utcnow()
            await self.session.commit()
        return {
            "session_id": str(tutoring_session.id),
            "status": tutoring_session.status,
            "ended_at": tutoring_session.ended_at,
        }

    # ---------- 学生提问 ----------
    async def create_student_turn(
        self,
        account_id: int,
        child_id: int,
        session_id: int,
        *,
        ask_type: str,
        text: str | None,
        audio_bytes: bytes | None,
        audio_suffix: str | None,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        self._require_active(tutoring_session)
        turns = await self.repository.list_turns(session_id)
        student_turns = [turn for turn in turns if turn.speaker == "student"]
        max_rounds = int(
            await self.config.get_number("tutoring.max_follow_up_rounds", 3)
        )
        if len(student_turns) >= 1 + max_rounds:
            raise FollowUpLimitReached()

        turn_no = max((turn.turn_no for turn in turns), default=0) + 1
        audio_path = None
        transcript_text = None
        requires_confirmation = False

        if ask_type == "voice":
            if not audio_bytes:
                raise AIUnavailable("没有收到语音文件")
            max_seconds = int(
                await self.config.get_number("tutoring.max_audio_seconds", 30)
            )
            duration = probe_audio_seconds(audio_bytes)
            if duration is not None and duration > max_seconds:
                raise AudioTooLong(
                    f"录音约 {duration:.1f} 秒，超过 {max_seconds} 秒上限"
                )
            audio_path = save_bytes(
                audio_bytes,
                child_id=child_id,
                kind="student_audio",
                suffix=audio_suffix or ".m4a",
            )
            started = time.monotonic()
            try:
                transcript_text = await asyncio.to_thread(
                    transcribe_audio, resolve(audio_path)
                )
            except AIUnavailable as exc:
                await log_ai_call(
                    call_type="asr",
                    provider="dashscope",
                    model=settings.llm.asr_model,
                    status="failed",
                    latency_ms=_elapsed_ms(started),
                    child_id=child_id,
                    tutoring_session_id=session_id,
                    error_code=exc.code,
                )
                delete(audio_path)
                raise
            await log_ai_call(
                call_type="asr",
                provider="dashscope",
                model=settings.llm.asr_model,
                status="success",
                latency_ms=_elapsed_ms(started),
                child_id=child_id,
                tutoring_session_id=session_id,
            )
            requires_confirmation = True
        else:
            transcript_text = (text or "").strip()
            if not transcript_text:
                raise AIUnavailable("提问文本为空")

        turn = TutoringTurn(
            session_id=session_id,
            turn_no=turn_no,
            speaker="student",
            ask_type=ask_type,
            audio_path=audio_path,
            transcript_text=transcript_text,
            transcript_confirmed=0 if requires_confirmation else 1,
            content_text=None,
            step_no=None,
            reply_audio_path=None,
            is_degraded=0,
            media_purged_at=None,
        )
        self.session.add(turn)
        await self.session.commit()

        total_student = len(student_turns) + 1
        quota = await self.today_quota(child_id)
        return {
            "turn_id": str(turn.id),
            "turn_no": turn.turn_no,
            "ask_type": turn.ask_type,
            "transcript_text": turn.transcript_text,
            "transcript_confirmed": bool(turn.transcript_confirmed),
            "requires_confirmation": requires_confirmation,
            "follow_up_remaining": max(0, max_rounds - max(0, total_student - 1)),
            "daily_quota": quota,
        }

    async def confirm_transcript(
        self,
        account_id: int,
        child_id: int,
        turn_id: int,
        transcript_text: str,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        turn = await self.repository.get_turn(turn_id)
        if turn is None:
            raise NotFoundError("辅导轮次不存在")
        tutoring_session = await self._require_session(child_id, turn.session_id)
        self._require_active(tutoring_session)
        if turn.speaker != "student" or turn.ask_type != "voice":
            raise TranscriptUnconfirmed("只有学生语音轮次需要确认转写")
        if await self.repository.has_tutor_reply_after(turn.session_id, turn.turn_no):
            raise TranscriptUnconfirmed("讲解已生成，不能再修改转写文本")

        turn.transcript_text = transcript_text
        turn.transcript_confirmed = 1
        await self.session.commit()
        return {
            "turn_id": str(turn.id),
            "transcript_text": turn.transcript_text,
            "transcript_confirmed": True,
        }

    # ---------- 分步提示 ----------
    async def generate_tutor_replies(
        self, account_id: int, child_id: int, session_id: int, source_turn_id: int
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        self._require_active(tutoring_session)
        source_turn = await self.repository.get_turn(source_turn_id)
        if source_turn is None or source_turn.session_id != session_id:
            raise NotFoundError("提问轮次不存在")
        if source_turn.speaker != "student":
            raise TranscriptUnconfirmed("只能针对学生提问生成提示")
        if source_turn.ask_type == "voice" and not source_turn.transcript_confirmed:
            raise TranscriptUnconfirmed()

        turns = await self.repository.list_turns(session_id)
        tutor_turns = [turn for turn in turns if turn.speaker == "tutor"]
        quota = await self.today_quota(child_id)
        if not tutor_turns and quota["remaining"] <= 0:
            raise DailyTutoringLimitReached()

        question = None
        if tutoring_session.question_id:
            question = await self.content.get_question(tutoring_session.question_id)
        question_text = (
            question["stem"]
            if question
            else (tutoring_session.confirmed_text or source_turn.transcript_text or "")
        )
        student_question = source_turn.transcript_text or "这道题怎么做？"

        materials: list[dict] = []
        try:
            materials = await search_materials(
                f"{question_text} {student_question}",
                limit=3,
                knowledge_point_id=tutoring_session.knowledge_point_id,
            )
        except AIUnavailable:
            materials = []

        started = time.monotonic()
        degraded = False
        try:
            steps = await generate_step_hints(
                question_text=question_text,
                student_question=student_question,
                materials=materials,
            )
            await log_ai_call(
                call_type="llm",
                provider=text_llm_provider(),
                model=text_llm_model(),
                status="success",
                latency_ms=_elapsed_ms(started),
                child_id=child_id,
                tutoring_session_id=session_id,
            )
        except AIUnavailable as exc:
            await log_ai_call(
                call_type="llm",
                provider=text_llm_provider(),
                model=text_llm_model(),
                status="failed",
                latency_ms=_elapsed_ms(started),
                child_id=child_id,
                tutoring_session_id=session_id,
                error_code=exc.code,
            )
            if question and question.get("explanation"):
                steps = [question["explanation"]]
                degraded = True
                tutoring_session.is_degraded = 1
                tutoring_session.degrade_reason = "llm_unavailable"
            else:
                raise

        steps = [step.strip() for step in steps if step.strip()][:3]
        if not steps:
            raise AIUnavailable("辅导模型未返回有效步骤")

        start_no = max((turn.turn_no for turn in turns), default=0) + 1
        created: list[TutoringTurn] = []
        for index, step in enumerate(steps):
            turn = TutoringTurn(
                session_id=session_id,
                turn_no=start_no + index,
                speaker="tutor",
                ask_type=None,
                audio_path=None,
                transcript_text=None,
                transcript_confirmed=0,
                content_text=step[:1000],
                step_no=index + 1,
                reply_audio_path=None,
                is_degraded=1 if degraded else 0,
                media_purged_at=None,
            )
            self.session.add(turn)
            await self.session.flush()
            if tts_available():
                relative, target = new_path(
                    child_id=child_id, kind="reply_audio", suffix=".mp3"
                )
                tts_started = time.monotonic()
                try:
                    await synthesize_speech(step, target)
                    turn.reply_audio_path = relative
                    await log_ai_call(
                        call_type="tts",
                        provider=tts_provider(),
                        model=tts_model(),
                        status="success",
                        latency_ms=_elapsed_ms(tts_started),
                        child_id=child_id,
                        tutoring_session_id=session_id,
                    )
                except AIUnavailable as exc:
                    delete(relative)
                    await log_ai_call(
                        call_type="tts",
                        provider=tts_provider(),
                        model=tts_model(),
                        status="failed",
                        latency_ms=_elapsed_ms(tts_started),
                        child_id=child_id,
                        tutoring_session_id=session_id,
                        error_code=exc.code,
                    )
            created.append(turn)

        await self.session.commit()
        quota = await self.today_quota(child_id)
        return {
            "turns": [self._serialize_turn(turn, child_id) for turn in created],
            "degraded": degraded,
            "follow_up_remaining": max(
                0,
                int(await self.config.get_number("tutoring.max_follow_up_rounds", 3))
                - max(0, len([t for t in turns if t.speaker == "student"]) - 1),
            ),
            "daily_quota": quota,
        }

    # ---------- 媒体 ----------
    async def get_image_path(
        self, account_id: int, child_id: int, session_id: int
    ) -> Path:
        await self.accounts.ensure_child(account_id, child_id)
        tutoring_session = await self._require_session(child_id, session_id)
        if not tutoring_session.original_image_path:
            raise NotFoundError("原图不存在或已清理")
        return resolve(tutoring_session.original_image_path)

    async def get_turn_audio_path(
        self, account_id: int, child_id: int, turn_id: int, *, reply: bool
    ) -> Path:
        await self.accounts.ensure_child(account_id, child_id)
        turn = await self.repository.get_turn(turn_id)
        if turn is None:
            raise NotFoundError("辅导轮次不存在")
        await self._require_session(child_id, turn.session_id)
        path = turn.reply_audio_path if reply else turn.audio_path
        if not path:
            raise NotFoundError("音频不存在或已清理")
        return resolve(path)

    # ---------- 工具 ----------
    async def today_quota(self, child_id: int) -> dict:
        start_utc, end_utc = shanghai_day_bounds_utc(shanghai_today())
        used = await self.repository.count_today_used(child_id, start_utc, end_utc)
        limit = int(await self.config.get_number("tutoring.daily_limit_value", 5))
        return {
            "limit": limit,
            "used": used,
            "remaining": max(0, limit - used),
        }

    async def _infer_knowledge_point(self, text: str) -> int | None:
        for code, keywords in _KP_KEYWORDS:
            if any(keyword in text for keyword in keywords):
                point = await self.content.find_knowledge_point_by_code(code)
                return point["id"] if point else None
        return None

    async def _require_session(
        self, child_id: int, session_id: int
    ) -> TutoringSession:
        tutoring_session = await self.repository.get_by_id(session_id)
        if tutoring_session is None or tutoring_session.child_id != child_id:
            raise NotFoundError("辅导会话不存在")
        return tutoring_session

    @staticmethod
    def _require_active(tutoring_session: TutoringSession) -> None:
        if tutoring_session.status != "active":
            raise SessionEnded()

    def _serialize_session(
        self,
        tutoring_session: TutoringSession,
        turns: list[TutoringTurn],
        *,
        include_turns: bool = False,
    ) -> dict:
        data = {
            "session_id": str(tutoring_session.id),
            "status": tutoring_session.status,
            "match_type": tutoring_session.match_type,
            "question_id": str(tutoring_session.question_id)
            if tutoring_session.question_id
            else None,
            "knowledge_point_id": str(tutoring_session.knowledge_point_id)
            if tutoring_session.knowledge_point_id
            else None,
            "confirmed_text": tutoring_session.confirmed_text,
            "is_degraded": bool(tutoring_session.is_degraded),
            "started_at": tutoring_session.started_at,
            "ended_at": tutoring_session.ended_at,
            "image_url": (
                f"/children/{tutoring_session.child_id}/tutoring/sessions/"
                f"{tutoring_session.id}/image"
                if tutoring_session.original_image_path
                else None
            ),
            "recognition": tutoring_session.recognized_json,
        }
        if include_turns:
            data["recognized_text"] = tutoring_session.recognized_text
            data["turns"] = [
                self._serialize_turn(turn, tutoring_session.child_id)
                for turn in turns
            ]
        return data

    @staticmethod
    def _serialize_turn(turn: TutoringTurn, child_id: int) -> dict:
        return {
            "id": str(turn.id),
            "turn_no": turn.turn_no,
            "speaker": turn.speaker,
            "ask_type": turn.ask_type,
            "transcript_text": turn.transcript_text,
            "transcript_confirmed": bool(turn.transcript_confirmed),
            "content_text": turn.content_text,
            "step_no": turn.step_no,
            "is_degraded": bool(turn.is_degraded),
            "audio_url": (
                f"/children/{child_id}/tutoring/turns/{turn.id}/audio"
                if turn.audio_path
                else None
            ),
            "reply_audio_url": (
                f"/children/{child_id}/tutoring/turns/{turn.id}/reply-audio"
                if turn.reply_audio_path
                else None
            ),
        }


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)
