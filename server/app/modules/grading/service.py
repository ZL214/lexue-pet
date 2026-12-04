import copy
import re
import time
from decimal import Decimal, InvalidOperation

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import shanghai_today, utcnow
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService
from app.modules.plan.service import PlanService
from app.modules.rewards.config_service import RuleConfigService
from app.modules.wrongbook.service import WrongbookService

from .exceptions import QuestionNotGradable
from .models import AnswerRecord
from .repository import AnswerRecordRepository

_IDEMPOTENCY_TTL_SECONDS = 600
_IDEMPOTENCY_CACHE: dict[tuple[int, int, str], tuple[float, dict]] = {}

_JUDGE_TRUE = {"true", "对", "正确", "√", "1", "yes", "是"}
_JUDGE_FALSE = {"false", "错", "错误", "×", "x", "0", "no", "否"}
# BR-07 约等于规则：答案前的「≈ / 约 / 大约 / 约等于」视为同一数值
_APPROX_PREFIX = re.compile(r"^\s*(约等于|约为|大约|约|≈|~)\s*")
_NUMERIC_TOLERANCE = Decimal("0.000001")
_UNIT_SUFFIXES = (
    "厘米", "分米", "千米", "毫米", "米", "千克", "克", "颗", "个", "人",
    "元", "角", "分", "小时", "分钟", "时", "秒", "度",
)


def _normalize_judge(value: str) -> str | None:
    text = value.strip().lower()
    if text in _JUDGE_TRUE:
        return "true"
    if text in _JUDGE_FALSE:
        return "false"
    return None


def _normalize_number(value: str) -> Decimal | None:
    text = _APPROX_PREFIX.sub("", value.strip())
    text = text.replace("≈", "").strip()
    text = text.translate(
        str.maketrans("０１２３４５６７８９．－＋", "0123456789.-+")
    )
    text = text.replace(" ", "").replace(",", "").rstrip("。.")
    text = re.sub(r"(厘米|分米|千米|毫米|米|千克|克|颗|个|人|元|角|分|小时|分钟|时|秒|度)$", "", text)
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


class GradingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = AnswerRecordRepository(session)
        self.plan = PlanService(session)
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.wrongbook = WrongbookService(session)
        self.config = RuleConfigService(session)

    async def submit_answer(
        self,
        account_id: int,
        child_id: int,
        task_item_id: int,
        answer_text: str,
        idempotency_key: str,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        cache_key = (child_id, task_item_id, idempotency_key)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached

        context = await self.plan.get_item_context(child_id, task_item_id)

        from app.modules.plan.exceptions import TaskExpired

        if context["task_status"] == "expired":
            raise TaskExpired()
        if context["task_date"] != shanghai_today():
            await self.plan.expire_task_if_stale(context["task_id"])
            raise TaskExpired("任务已过期，不能再作答")
        if context["item_status"] == "skipped":
            raise QuestionNotGradable("题目已跳过，无法作答")

        question = await self.content.get_question(context["question_id"])
        if question is None or question["tutoring_only"]:
            raise QuestionNotGradable()
        is_approved = question["status"] == "approved"
        is_family_pending = (
            question["status"] == "pending"
            and question.get("owner_child_id") == child_id
        )
        if not (is_approved or is_family_pending):
            raise QuestionNotGradable()

        attempt_no = (
            await self.repository.count_attempts(task_item_id, context["question_id"]) + 1
        )
        graded = self._grade(question, answer_text)
        # BR-08：看过这道题的辅导提示后，后续改正不计入「独立改正」
        hint_viewed = (
            await self.repository.count_tutor_turns_for_question(
                child_id, context["question_id"]
            )
            > 0
        )

        answer = AnswerRecord(
            child_id=child_id,
            task_item_id=task_item_id,
            question_id=context["question_id"],
            attempt_no=attempt_no,
            answer_text=answer_text,
            is_correct=graded["is_correct"],
            judge_method=graded["method"],
            judge_detail_json=graded["detail"],
            hint_viewed=hint_viewed,
            answer_source=context["item_type"],
            answered_at=utcnow(),
        )
        self.repository.add(answer)
        await self.session.flush()

        wrong_info = None
        wrong_response = None
        if context["item_type"] == "review":
            wrong_info = await self.wrongbook.apply_review(
                child_id, context["question_id"], graded["is_correct"]
            )
            if wrong_info is not None:
                answer.wrong_question_id = wrong_info["id"]
                wrong_response = {
                    "id": str(wrong_info["id"]),
                    "status": wrong_info["status"],
                }
        elif attempt_no == 1 and not graded["is_correct"]:
            wrong_info = await self.wrongbook.record_first_wrong(
                child_id,
                context["question_id"],
                question["knowledge_point_id"],
                answer.id,
                answer.answered_at,
            )
            if wrong_info is not None:
                wrong_response = {
                    "id": str(wrong_info["id"]),
                    "status": wrong_info["status"],
                }

        state = await self.plan.mark_item_completed(context["task_id"], task_item_id)
        if state["status"] == "completed":
            accuracy = await self.compute_first_accuracy(context["task_id"])
            threshold = await self.config.get_number("reward.extra_tier_b_threshold", 0.7)
            extra_status = "claimable" if accuracy >= threshold else "none"
            state = await self.plan.set_reward_eligibility(
                context["task_id"], "claimable", extra_status
            )

        await self.session.commit()

        response = {
            "attempt_no": attempt_no,
            "is_correct": graded["is_correct"],
            "correct_answer": question["standard_answer"],
            "explanation": question["explanation"],
            "task": {
                "completed_count": state["completed_count"],
                "total_count": state["total_count"],
                "status": state["status"],
                "base_reward_status": state["base_reward_status"],
                "extra_reward_status": state["extra_reward_status"],
            },
            "wrong_question": wrong_response,
        }
        self._cache_set(cache_key, response)
        return response

    async def has_answers_for_task(self, task_id: int) -> bool:
        item_ids = await self.plan.get_item_ids(task_id)
        return await self.repository.has_answers_for_items(item_ids)

    async def compute_first_accuracy(self, task_id: int) -> float:
        item_ids = await self.plan.get_practice_item_ids(task_id)
        answers = await self.repository.list_first_attempts(item_ids)
        if not answers:
            return 0.0
        correct = sum(1 for answer in answers if answer.is_correct)
        return correct / len(answers)

    async def get_question_answer_history(
        self, child_id: int, question_id: int
    ) -> list[dict]:
        rows = await self.repository.list_by_child_question(child_id, question_id)
        return [
            {
                "id": str(row.id),
                "attempt_no": row.attempt_no,
                "answer_text": row.answer_text,
                "is_correct": bool(row.is_correct),
                "answer_source": row.answer_source,
                "answered_at": row.answered_at,
                "judge_detail": row.judge_detail_json,
            }
            for row in rows
        ]

    async def list_answers_between(
        self,
        child_id: int,
        start_utc,
        end_utc,
    ) -> list[dict]:
        rows = await self.repository.list_between(child_id, start_utc, end_utc)
        return [
            {
                "id": row.id,
                "task_item_id": row.task_item_id,
                "question_id": row.question_id,
                "attempt_no": row.attempt_no,
                "is_correct": bool(row.is_correct),
                "hint_viewed": bool(row.hint_viewed),
                "answer_source": row.answer_source,
                "answered_at": row.answered_at,
                "wrong_question_id": row.wrong_question_id,
            }
            for row in rows
        ]

    def _grade(self, question: dict, answer_text: str) -> dict:
        question_type = question["question_type"]
        expected = (question["standard_answer"] or "").strip()
        actual = answer_text.strip()

        if question_type == "judge":
            expected_value = _normalize_judge(expected)
            actual_value = _normalize_judge(actual)
            return {
                "is_correct": expected_value is not None
                and expected_value == actual_value,
                "method": "rule",
                "detail": {
                    "expected": expected_value,
                    "actual": actual_value,
                    "rule": "judge_normalize",
                },
            }

        if question_type == "choice":
            expected_value = expected.upper()
            actual_value = actual.upper()
            return {
                "is_correct": expected_value == actual_value,
                "method": "rule",
                "detail": {
                    "expected": expected_value,
                    "actual": actual_value,
                    "rule": "choice_key",
                },
            }

        expected_number = _normalize_number(expected)
        actual_number = _normalize_number(actual)
        if expected_number is not None and actual_number is not None:
            within_tolerance = (
                expected_number == actual_number
                or abs(expected_number - actual_number) <= _NUMERIC_TOLERANCE
            )
            return {
                "is_correct": within_tolerance,
                "method": "standard_answer",
                "detail": {
                    "expected": str(expected_number),
                    "actual": str(actual_number),
                    "rule": "numeric_compare",
                    "tolerance": str(_NUMERIC_TOLERANCE),
                },
            }

        return {
            "is_correct": expected.lower() == actual.lower(),
            "method": "standard_answer",
            "detail": {
                "expected": expected,
                "actual": actual,
                "rule": "string_compare",
            },
        }

    @staticmethod
    def _cache_get(key: tuple[int, int, str]) -> dict | None:
        now = time.monotonic()
        for cached_key, (created_at, _) in list(_IDEMPOTENCY_CACHE.items()):
            if now - created_at > _IDEMPOTENCY_TTL_SECONDS:
                _IDEMPOTENCY_CACHE.pop(cached_key, None)
        entry = _IDEMPOTENCY_CACHE.get(key)
        return copy.deepcopy(entry[1]) if entry else None

    @staticmethod
    def _cache_set(key: tuple[int, int, str], response: dict) -> None:
        _IDEMPOTENCY_CACHE[key] = (time.monotonic(), copy.deepcopy(response))
