from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import shanghai_today, utcnow
from app.core.exceptions import BadRequestError
from app.modules.accounts.service import AccountService
from app.modules.content.service import ContentService
from app.modules.grading.service import GradingService
from app.modules.plan.service import PlanService
from app.modules.rewards.config_service import RuleConfigService
from app.modules.rewards.service import RewardsService
from app.modules.tutoring.service import TutoringService
from app.modules.wrongbook.service import WrongbookService

SHANGHAI_OFFSET = timedelta(hours=8)
_WINDOW_DAYS = {"7d": 7, "30d": 30}
_WINDOW_LABELS = {"7d": "近 7 天", "30d": "近 30 天", "all": "全部时间"}


def _shanghai_day_start_utc(day: date) -> datetime:
    return datetime.combine(day, time.min) - SHANGHAI_OFFSET


def _window_range(window: str):
    if window == "all":
        return None, None, None, None
    days = _WINDOW_DAYS[window]
    end_date = shanghai_today()
    start_date = end_date - timedelta(days=days - 1)
    start_utc = _shanghai_day_start_utc(start_date)
    end_utc = _shanghai_day_start_utc(end_date) + timedelta(days=1)
    return start_date, end_date, start_utc, end_utc


def _rate(part: int, total: int) -> float:
    return round(part / total, 4) if total else 0.0


def _first_and_final(answers: list[dict]) -> tuple[float, float, int]:
    ordered = sorted(answers, key=lambda row: (row["answered_at"], row["id"]))
    first_by_question: dict[int, dict] = {}
    latest_by_question: dict[int, dict] = {}
    for answer in ordered:
        question_id = answer["question_id"]
        latest_by_question[question_id] = answer
        if answer["attempt_no"] == 1:
            first_by_question.setdefault(question_id, answer)

    first_rate = _rate(
        sum(1 for answer in first_by_question.values() if answer["is_correct"]),
        len(first_by_question),
    )
    final_rate = _rate(
        sum(1 for answer in latest_by_question.values() if answer["is_correct"]),
        len(latest_by_question),
    )
    return first_rate, final_rate, len(latest_by_question)


class StatsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.content = ContentService(session)
        self.plan = PlanService(session)
        self.grading = GradingService(session)
        self.wrongbook = WrongbookService(session)
        self.rewards = RewardsService(session)
        self.tutoring = TutoringService(session)
        self.config = RuleConfigService(session)

    async def overview(self, parent_id: int, child_id: int, window: str) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        start_date, end_date, start_utc, end_utc = _window_range(window)

        tasks = await self.plan.list_tasks_between(child_id, start_date, end_date)
        answers = await self.grading.list_answers_between(child_id, start_utc, end_utc)
        wrongs = await self.wrongbook.list_wrongs_between(child_id, start_utc, end_utc)

        completed_tasks = sum(1 for task in tasks if task["status"] == "completed")
        first_rate, final_rate, total_answered = _first_and_final(answers)
        independent_questions = {
            answer["question_id"]
            for answer in answers
            if answer["attempt_no"] > 1
            and answer["is_correct"]
            and not answer["hint_viewed"]
        }
        daily_limit = int(
            await self.config.get_number("tutoring.daily_limit_value", 5)
        )
        today_used = await self.tutoring.today_used(child_id)

        return {
            "window": window,
            "task_completion": {
                "completed": completed_tasks,
                "total": len(tasks),
                "rate": _rate(completed_tasks, len(tasks)),
            },
            "accuracy": {
                "first_rate": first_rate,
                "final_rate": final_rate,
                "total_answered": total_answered,
            },
            "effective_learning": {
                "answers": len(answers),
                "independent_corrections": len(independent_questions),
            },
            "tutoring": {
                "today_used": today_used,
                "daily_limit": daily_limit,
                "remaining": max(0, daily_limit - today_used),
            },
            "wrong_question_count": sum(
                1 for wrong in wrongs if wrong["status"] == "learning"
            ),
        }

    async def knowledge_points(
        self, parent_id: int, child_id: int, window: str, page: int, page_size: int
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        _, _, start_utc, end_utc = _window_range(window)

        answers = await self.grading.list_answers_between(child_id, start_utc, end_utc)
        wrongs = await self.wrongbook.list_wrongs_between(child_id, start_utc, end_utc)
        questions = await self.content.get_questions_map(
            sorted({answer["question_id"] for answer in answers})
        )
        kp_page = await self.content.list_knowledge_points(1, 100)
        kp_meta = {int(item["id"]): item for item in kp_page["items"]}

        answers_by_kp: dict[int, list[dict]] = {}
        for answer in answers:
            question = questions.get(answer["question_id"])
            if question is None:
                continue
            answers_by_kp.setdefault(question["knowledge_point_id"], []).append(answer)

        wrongs_by_kp: dict[int, int] = {}
        for wrong in wrongs:
            if wrong["status"] == "learning":
                wrongs_by_kp[wrong["knowledge_point_id"]] = (
                    wrongs_by_kp.get(wrong["knowledge_point_id"], 0) + 1
                )

        kp_ids = set(answers_by_kp) | set(wrongs_by_kp)
        rows = []
        for kp_id in kp_ids:
            kp_answers = answers_by_kp.get(kp_id, [])
            first_rate, final_rate, total_answered = _first_and_final(kp_answers)
            meta = kp_meta.get(kp_id, {})
            rows.append(
                {
                    "knowledge_point_id": str(kp_id),
                    "name": meta.get("name", "未知知识点"),
                    "total_answered": total_answered,
                    "first_rate": first_rate,
                    "final_rate": final_rate,
                    "wrong_count": wrongs_by_kp.get(kp_id, 0),
                    "sort_order": meta.get("sort_order", 9999),
                }
            )

        rows.sort(key=lambda row: (row["sort_order"], row["knowledge_point_id"]))
        total = len(rows)
        start = (page - 1) * page_size
        items = [
            {key: value for key, value in row.items() if key != "sort_order"}
            for row in rows[start : start + page_size]
        ]
        return {"items": items, "page": page, "page_size": page_size, "total": total}

    async def learning_summary(self, parent_id: int, child_id: int, window: str) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        start_date, end_date, start_utc, end_utc = _window_range(window)
        tasks = await self.plan.list_tasks_between(child_id, start_date, end_date)
        answers = await self.grading.list_answers_between(child_id, start_utc, end_utc)
        wrongs = await self.wrongbook.list_wrongs_between(child_id, start_utc, end_utc)

        completed_tasks = sum(1 for task in tasks if task["status"] == "completed")
        first_rate, _, total_answered = _first_and_final(answers)
        wrong_count = sum(1 for wrong in wrongs if wrong["status"] == "learning")
        period = _WINDOW_LABELS[window]

        if not tasks and not answers:
            summary = f"{period}还没有学习记录，先完成一次每日任务试试。"
        else:
            summary = (
                f"{period}完成了 {completed_tasks} 天任务，作答 {total_answered} 道题，"
                f"首答正确率 {round(first_rate * 100)}%。"
            )
            if wrong_count:
                summary += f"目前还有 {wrong_count} 道错题待复习。"

        suggestions = []
        if wrong_count:
            suggestions.append("每天复习 1–2 道错题，答对一次就会标记为已掌握。")
        if total_answered and first_rate < 0.7:
            suggestions.append("先做基础练习，把错题弄懂，再慢慢增加题量。")
        if not tasks:
            suggestions.append("可以从每天 2–4 道基础练习开始。")
        if not suggestions:
            suggestions.append("保持现在的节奏，学完可以喂喂宠物。")

        result = {
            "summary": summary,
            "suggestions": suggestions,
            "generated_by": "rule",
            "degraded": True,
            "generated_at": utcnow(),
            "based_on": {
                "task_count": completed_tasks,
                "answer_count": len(answers),
                "wrong_count": wrong_count,
            },
        }

        # 有学习记录时优先用 LangChain + 本地模型生成总结；失败自动降级为上面的规则版
        if tasks or answers:
            import time

            from app.agents import AIUnavailable
            from app.agents.call_log import log_ai_call
            from app.agents.learning_summary import generate_learning_summary
            from app.agents.providers import text_llm_model, text_llm_provider

            started = time.monotonic()
            try:
                ai = await generate_learning_summary(
                    period=period,
                    stats={
                        "completed_tasks": completed_tasks,
                        "total_answered": total_answered,
                        "first_rate": first_rate,
                        "wrong_count": wrong_count,
                    },
                )
            except AIUnavailable:
                await log_ai_call(
                    call_type="llm",
                    provider=text_llm_provider(),
                    model=text_llm_model(),
                    status="failed",
                    latency_ms=int((time.monotonic() - started) * 1000),
                    child_id=child_id,
                    error_code="AI_UNAVAILABLE",
                )
            else:
                result["summary"] = ai["summary"]
                result["suggestions"] = ai["suggestions"]
                result["generated_by"] = "llm"
                result["degraded"] = False
                await log_ai_call(
                    call_type="llm",
                    provider=text_llm_provider(),
                    model=text_llm_model(),
                    status="success",
                    latency_ms=int((time.monotonic() - started) * 1000),
                    child_id=child_id,
                )

        return result

    async def activity(
        self,
        parent_id: int,
        child_id: int,
        *,
        from_dt: datetime | None,
        to_dt: datetime | None,
        event_type: str | None,
        page: int,
        page_size: int,
    ) -> dict:
        await self.accounts.ensure_child(parent_id, child_id)
        end_utc = _to_utc_naive(to_dt) if to_dt else utcnow()
        start_utc = _to_utc_naive(from_dt) if from_dt else end_utc - timedelta(days=7)
        if start_utc > end_utc:
            raise BadRequestError("开始时间不能晚于结束时间")
        if end_utc - start_utc > timedelta(days=90):
            raise BadRequestError("时间跨度不能超过 90 天")

        events: list[dict] = []
        if event_type in (None, "task"):
            events.extend(await self._task_events(child_id, start_utc, end_utc))
        if event_type in (None, "answer"):
            events.extend(await self._answer_events(child_id, start_utc, end_utc))
        if event_type in (None, "tutoring"):
            events.extend(await self._tutoring_events(child_id, start_utc, end_utc))
        if event_type in (None, "reward"):
            events.extend(await self._reward_events(child_id, start_utc, end_utc))

        events.sort(key=lambda event: (event["occurred_at"], event["ref_id"]), reverse=True)
        total = len(events)
        start = (page - 1) * page_size
        return {
            "items": events[start : start + page_size],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def _task_events(
        self, child_id: int, start_utc: datetime, end_utc: datetime
    ) -> list[dict]:
        start_date = (start_utc + SHANGHAI_OFFSET).date()
        end_date = (end_utc + SHANGHAI_OFFSET).date()
        tasks = await self.plan.list_tasks_between(child_id, start_date, end_date)
        events = []
        for task in tasks:
            if task["completed_at"] and start_utc <= task["completed_at"] < end_utc:
                events.append(
                    self._event("task", "完成每日任务", task["completed_at"], "daily_task", task["id"])
                )
            elif start_utc <= task["generated_at"] < end_utc:
                events.append(
                    self._event("task", "生成每日任务", task["generated_at"], "daily_task", task["id"])
                )
        return events

    async def _answer_events(
        self, child_id: int, start_utc: datetime, end_utc: datetime
    ) -> list[dict]:
        answers = await self.grading.list_answers_between(child_id, start_utc, end_utc)
        events = []
        for answer in answers:
            prefix = "复习" if answer["answer_source"] == "review" else "练习"
            result = "答对" if answer["is_correct"] else "答错"
            events.append(
                self._event(
                    "answer",
                    f"{prefix}第 {answer['attempt_no']} 次{result}",
                    answer["answered_at"],
                    "answer_record",
                    answer["id"],
                )
            )
        return events

    async def _tutoring_events(
        self, child_id: int, start_utc: datetime, end_utc: datetime
    ) -> list[dict]:
        sessions = await self.tutoring.list_sessions_between(child_id, start_utc, end_utc)
        return [
            self._event(
                "tutoring",
                f"辅导会话{'（基础解析）' if session['is_degraded'] else ''}",
                session["started_at"],
                "tutoring_session",
                session["id"],
            )
            for session in sessions
        ]

    async def _reward_events(
        self, child_id: int, start_utc: datetime, end_utc: datetime
    ) -> list[dict]:
        ledger = await self.rewards.list_ledger_between(child_id, start_utc, end_utc)
        return [
            self._event(
                "reward",
                f"{row['note']}（{row['change_amount']:+d} 积分）",
                row["created_at"],
                "point_ledger",
                row["id"],
            )
            for row in ledger
        ]

    @staticmethod
    def _event(
        event_type: str,
        summary: str,
        occurred_at: datetime,
        ref_type: str,
        ref_id: int,
    ) -> dict:
        return {
            "event_type": event_type,
            "occurred_at": occurred_at,
            "summary": summary,
            "ref_type": ref_type,
            "ref_id": str(ref_id),
        }


def _to_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value
