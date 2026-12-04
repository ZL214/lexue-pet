from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import shanghai_today
from app.modules.accounts.service import AccountService
from app.modules.plan.exceptions import TaskExpired
from app.modules.plan.service import PlanService

from .config_service import RuleConfigService
from .exceptions import (
    DailyPointsCapReached,
    InsufficientPoints,
    RewardAlreadyClaimed,
    RewardNotClaimable,
)
from .models import PointLedger
from .repository import PointLedgerRepository, shanghai_day_bounds_utc


class RewardsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = PointLedgerRepository(session)
        self.config = RuleConfigService(session)
        self.plan = PlanService(session)
        self.accounts = AccountService(session)

    async def get_balance(self, child_id: int) -> int:
        return await self.repository.get_balance(child_id)

    async def _daily_used(self, child_id: int) -> int:
        start_utc, end_utc = shanghai_day_bounds_utc(shanghai_today())
        return await self.repository.sum_positive_between(child_id, start_utc, end_utc)

    async def grant_points(
        self,
        child_id: int,
        amount: int,
        source_type: str,
        ref_type: str | None,
        ref_id: int | None,
        idempotency_key: str,
        note: str,
    ) -> PointLedger | None:
        if amount <= 0:
            return None

        existing = await self.repository.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing

        cap = int(await self.config.get_number("reward.daily_points_cap", 100))
        used = await self._daily_used(child_id)
        if used + amount > cap:
            raise DailyPointsCapReached(f"今日积分已达上限 {cap}")

        balance = await self.get_balance(child_id)
        ledger = PointLedger(
            child_id=child_id,
            change_amount=amount,
            balance_after=balance + amount,
            source_type=source_type,
            ref_type=ref_type,
            ref_id=ref_id,
            idempotency_key=idempotency_key,
            note=note,
        )
        self.repository.add(ledger)
        await self.session.flush()
        return ledger

    async def spend_points(
        self,
        child_id: int,
        amount: int,
        source_type: str,
        ref_type: str | None,
        ref_id: int | None,
        idempotency_key: str,
        note: str,
    ) -> PointLedger:
        existing = await self.repository.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing

        balance = await self.get_balance(child_id)
        if balance < amount:
            raise InsufficientPoints(f"积分不足，当前余额 {balance}")

        ledger = PointLedger(
            child_id=child_id,
            change_amount=-amount,
            balance_after=balance - amount,
            source_type=source_type,
            ref_type=ref_type,
            ref_id=ref_id,
            idempotency_key=idempotency_key,
            note=note,
        )
        self.repository.add(ledger)
        await self.session.flush()
        return ledger

    async def claim_reward(
        self,
        account_id: int,
        child_id: int,
        task_id: int,
        reward_type: str,
        idempotency_key: str,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        state = await self.plan.get_task_state_for_child(child_id, task_id)
        if state.get("task_date") != shanghai_today():
            raise TaskExpired("任务已过期，奖励不补发")
        if state["status"] != "completed":
            raise RewardNotClaimable("任务尚未完成")

        if reward_type == "basic":
            if state["base_reward_status"] == "claimed":
                raise RewardAlreadyClaimed()
            if state["base_reward_status"] != "claimable":
                raise RewardNotClaimable()
            points = int(await self.config.get_number("reward.base_points", 30))
            ledger = await self.grant_points(
                child_id,
                points,
                "base_reward",
                "daily_task",
                task_id,
                f"base_reward:{child_id}:{state['task_date']}",
                "完成每日任务基础奖励",
            )
        else:
            if state["extra_reward_status"] == "claimed":
                raise RewardAlreadyClaimed()
            if state["extra_reward_status"] != "claimable":
                raise RewardNotClaimable("首答正确率未达到额外奖励档位")

            from app.modules.grading.service import GradingService

            accuracy = await GradingService(self.session).compute_first_accuracy(task_id)
            tier_a_threshold = await self.config.get_number(
                "reward.extra_tier_a_threshold", 0.9
            )
            tier_b_threshold = await self.config.get_number(
                "reward.extra_tier_b_threshold", 0.7
            )
            if accuracy >= tier_a_threshold:
                points = int(await self.config.get_number("reward.extra_tier_a_points", 20))
            elif accuracy >= tier_b_threshold:
                points = int(await self.config.get_number("reward.extra_tier_b_points", 10))
            else:
                raise RewardNotClaimable("首答正确率未达到额外奖励档位")

            ledger = await self.grant_points(
                child_id,
                points,
                "extra_reward",
                "daily_task",
                task_id,
                f"extra_reward:{child_id}:{state['task_date']}",
                f"首答正确率 {accuracy:.0%} 额外奖励",
            )

        state = await self.plan.mark_reward_claimed(task_id, reward_type)
        await self.session.commit()

        balance_after = ledger.balance_after if ledger else await self.get_balance(child_id)
        return {
            "reward_type": reward_type,
            "points_granted": points,
            "balance_after": balance_after,
            "ledger_entry_id": str(ledger.id) if ledger else None,
            "daily_points_used": await self._daily_used(child_id),
            "daily_points_cap": int(await self.config.get_number("reward.daily_points_cap", 100)),
            "task": {
                "base_reward_status": state["base_reward_status"],
                "extra_reward_status": state["extra_reward_status"],
            },
        }

    async def list_ledger(
        self, account_id: int, child_id: int, page: int, page_size: int
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        total = await self.repository.count_by_child(child_id)
        rows = await self.repository.list_by_child(
            child_id, (page - 1) * page_size, page_size
        )
        return {
            "items": [
                {
                    "id": str(row.id),
                    "change_amount": row.change_amount,
                    "balance_after": row.balance_after,
                    "source_type": row.source_type,
                    "note": row.note,
                    "created_at": row.created_at,
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def get_progress(self, account_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        balance = await self.get_balance(child_id)
        today = await self.plan.get_today_counts(child_id)

        from app.modules.pet.service import PetService

        summary = await PetService(self.session).summary(child_id)
        return {
            "points_balance": balance,
            "pet_name": summary["name"],
            "today": {"completed": today["completed"], "total": today["total"]},
            "pet_stage": summary["stage"],
            "badges": {
                "claimed": summary["badges_claimed"],
                "total": summary["badges_total"],
            },
        }

    async def list_ledger_between(
        self,
        child_id: int,
        start_utc,
        end_utc,
    ) -> list[dict]:
        rows = await self.repository.list_between(child_id, start_utc, end_utc)
        return [
            {
                "id": row.id,
                "change_amount": row.change_amount,
                "balance_after": row.balance_after,
                "source_type": row.source_type,
                "note": row.note,
                "created_at": row.created_at,
            }
            for row in rows
        ]
