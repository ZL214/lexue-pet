from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utcnow
from app.core.exceptions import NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.plan.service import PlanService
from app.modules.rewards.config_service import RuleConfigService
from app.modules.rewards.service import RewardsService

from .exceptions import (
    BadgeAlreadyClaimed,
    BadgeNotClaimable,
    InvalidPetSkin,
    PetAlreadyAdopted,
    PetNotAdopted,
)
from .models import BadgeDef, ChildBadge, Pet, PetActionLog
from .repository import (
    BadgeDefRepository,
    ChildBadgeRepository,
    PetActionLogRepository,
    PetRepository,
    PetSkinRepository,
    PetStageAssetRepository,
)

STAGE_NAMES = {1: "幼年", 2: "成年", 3: "完全体"}
# 前端按字符串键索引，且固定使用三阶段；用常量固定键集合，避免库中缺行时前端取不到键
STAGE_KEYS = (1, 2, 3)


class PetService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.accounts = AccountService(session)
        self.plan = PlanService(session)
        self.rewards = RewardsService(session)
        self.config = RuleConfigService(session)
        self.pets = PetRepository(session)
        self.skins = PetSkinRepository(session)
        self.stage_assets = PetStageAssetRepository(session)
        self.logs = PetActionLogRepository(session)
        self.badges = BadgeDefRepository(session)
        self.child_badges = ChildBadgeRepository(session)

    # ---------- 宠物 ----------
    async def adopt(self, account_id: int, child_id: int, name: str | None) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        existing = await self.pets.get_by_child(child_id)
        if existing is not None:
            raise PetAlreadyAdopted()

        skins = await self.skins.list_active(0, 1)
        if not skins:
            raise NotFoundError("没有可用的宠物外观")

        default_name = str(await self.config.get("pet.default_name", "宠物"))
        pet = Pet(
            child_id=child_id,
            pet_skin_id=skins[0].id,
            name=name or default_name,
            growth_value=0,
            stage=1,
            adopted_at=utcnow(),
        )
        self.pets.add(pet)
        await self.session.commit()
        return await self._pet_payload(pet)

    async def get_pet(self, account_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        pet = await self.pets.get_by_child(child_id)
        if pet is None:
            raise PetNotAdopted()
        return await self._pet_payload(pet)

    async def list_skins(self, account_id: int, child_id: int) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        skins = await self.skins.list_active(0, 50)
        # 外观列表每次都要带三阶段形象，读一次全量后复用，避免每个外观各查一次
        stage_map = await self._stage_asset_map()
        return {
            "default_name": str(await self.config.get("pet.default_name", "宠物")),
            "items": [
                {
                    "id": str(skin.id),
                    "code": skin.code,
                    "name": skin.name,
                    "asset_path": skin.asset_path or "",
                    "stage_assets": {
                        str(stage): stage_map.get(stage, "") for stage in STAGE_KEYS
                    },
                }
                for skin in skins
            ],
        }

    async def name_for_child(self, child_id: int) -> str:
        pet = await self.pets.get_by_child(child_id)
        if pet is not None:
            return pet.name
        return str(await self.config.get("pet.default_name", "宠物"))

    async def act(
        self,
        account_id: int,
        child_id: int,
        action_type: str,
        pet_skin_id: int | None,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        pet = await self.pets.get_by_child(child_id)
        if pet is None:
            raise PetNotAdopted()

        if action_type == "feed":
            cost = int(await self.config.get_number("pet.feed_points_cost", 10))
            growth = int(await self.config.get_number("pet.feed_growth_value", 12))
            ledger = await self.rewards.spend_points(
                child_id,
                cost,
                "feed",
                "pet",
                pet.id,
                f"feed:{pet.id}:{uuid4().hex}",
                "喂养宠物",
            )
            pet.growth_value += growth
            await self._update_stage(pet)
            self.logs.add(
                PetActionLog(
                    pet_id=pet.id,
                    action_type="feed",
                    points_spent=cost,
                    growth_delta=growth,
                )
            )
            await self.session.commit()
            payload = await self._pet_payload(pet)
            return {
                "pet": payload,
                "points_change": -cost,
                "balance_after": ledger.balance_after,
                "growth_delta": growth,
                "ledger_entry_id": str(ledger.id),
            }

        if action_type == "touch":
            growth = int(await self.config.get_number("pet.touch_growth_value", 2))
            pet.growth_value += growth
            await self._update_stage(pet)
            self.logs.add(
                PetActionLog(
                    pet_id=pet.id,
                    action_type="touch",
                    points_spent=0,
                    growth_delta=growth,
                )
            )
            await self.session.commit()
            payload = await self._pet_payload(pet)
            return {
                "pet": payload,
                "points_change": 0,
                "balance_after": payload["points_balance"],
                "growth_delta": growth,
                "ledger_entry_id": None,
            }

        if pet_skin_id is None:
            raise InvalidPetSkin()
        skin = await self.skins.get_by_id(pet_skin_id)
        if skin is None or skin.status != "active":
            raise InvalidPetSkin()

        pet.pet_skin_id = skin.id
        self.logs.add(
            PetActionLog(
                pet_id=pet.id,
                action_type="skin",
                points_spent=0,
                growth_delta=0,
            )
        )
        await self.session.commit()
        payload = await self._pet_payload(pet)
        return {
            "pet": payload,
            "points_change": 0,
            "balance_after": payload["points_balance"],
            "growth_delta": 0,
            "ledger_entry_id": None,
        }

    async def _update_stage(self, pet: Pet) -> None:
        stage_1 = await self.config.get_number("pet.growth_stage_1_threshold", 50)
        stage_2 = await self.config.get_number("pet.growth_stage_2_threshold", 120)
        target = 3 if pet.growth_value >= stage_2 else 2 if pet.growth_value >= stage_1 else 1
        pet.stage = max(pet.stage, target)

    async def _stage_asset_map(self) -> dict[int, str]:
        """一次读出三阶段形象素材并转成 {stage: asset_path}。

        _pet_payload 会被 adopt/get_pet/act 反复调用，逐阶段单查会放大查询次数；
        这里用一次 list_all() 覆盖全部阶段，调用方按 stage 直接取用。
        """
        return {
            asset.stage: asset.asset_path or ""
            for asset in await self.stage_assets.list_all()
        }

    async def _pet_payload(self, pet: Pet) -> dict:
        balance = await self.rewards.get_balance(pet.child_id)
        stage_1 = await self.config.get_number("pet.growth_stage_1_threshold", 50)
        stage_2 = await self.config.get_number("pet.growth_stage_2_threshold", 120)
        if pet.stage == 1:
            next_threshold = int(stage_1)
        elif pet.stage == 2:
            next_threshold = int(stage_2)
        else:
            next_threshold = None
        skin = await self.skins.get_by_id(pet.pet_skin_id)
        stage_map = await self._stage_asset_map()
        return {
            "id": str(pet.id),
            "name": pet.name,
            "growth_value": pet.growth_value,
            "stage": pet.stage,
            "stage_name": STAGE_NAMES.get(pet.stage),
            # 该阶段未配置素材时给空字符串，由前端回落到占位形象，不打断宠物主流程
            "stage_asset_path": stage_map.get(pet.stage, ""),
            # 配饰路径留空表示不戴配饰，契约要求用 None 表达
            "accessory_path": (skin.asset_path or None) if skin else None,
            "pet_skin_id": str(pet.pet_skin_id),
            "skin_code": skin.code if skin else None,
            "next_stage_threshold": next_threshold,
            "points_balance": balance,
            "feed_points_cost": int(await self.config.get_number("pet.feed_points_cost", 10)),
            "feed_growth_value": int(
                await self.config.get_number("pet.feed_growth_value", 12)
            ),
            "adopted_at": pet.adopted_at,
        }

    # ---------- 徽章 ----------
    async def list_badges(
        self, account_id: int, child_id: int, page: int, page_size: int
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        total = await self.badges.count_active()
        badges = await self.badges.list_active((page - 1) * page_size, page_size)
        child_rows = {
            row.badge_id: row for row in await self.child_badges.list_by_child(child_id)
        }
        pet = await self.pets.get_by_child(child_id)

        items = []
        for badge in badges:
            row = child_rows.get(badge.id)
            met = await self._condition_met(child_id, badge, pet)
            claimable = met and (row is None or row.status == "claimable")
            items.append(
                {
                    "id": str(badge.id),
                    "code": badge.code,
                    "name": badge.name,
                    "description": badge.description,
                    "status": row.status if row else ("claimable" if claimable else "none"),
                    "reward_points": badge.reward_points,
                    "claimed_at": row.claimed_at if row else None,
                    "claimable": claimable,
                }
            )
        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def claim_badge(
        self,
        account_id: int,
        child_id: int,
        badge_id: int,
        idempotency_key: str,
    ) -> dict:
        await self.accounts.ensure_child(account_id, child_id)
        badge = await self.badges.get_by_id(badge_id)
        if badge is None or badge.status != "active":
            raise NotFoundError("徽章不存在")
        pet = await self.pets.get_by_child(child_id)
        if not await self._condition_met(child_id, badge, pet):
            raise BadgeNotClaimable()

        row = await self.child_badges.get(child_id, badge_id)
        if row is not None and row.status == "claimed":
            raise BadgeAlreadyClaimed()
        if row is None:
            row = ChildBadge(child_id=child_id, badge_id=badge_id, status="claimable")
            self.child_badges.add(row)
            await self.session.flush()

        ledger = None
        if badge.reward_points > 0:
            ledger = await self.rewards.grant_points(
                child_id,
                badge.reward_points,
                "badge",
                "badge",
                badge.id,
                f"badge:{child_id}:{badge.id}",
                f"领取徽章：{badge.name}",
            )

        row.status = "claimed"
        row.claimed_at = utcnow()
        await self.session.commit()
        balance = ledger.balance_after if ledger else await self.rewards.get_balance(child_id)
        return {
            "badge_id": str(badge.id),
            "status": "claimed",
            "points_granted": badge.reward_points,
            "balance_after": balance,
            "ledger_entry_id": str(ledger.id) if ledger else None,
        }

    async def _condition_met(
        self, child_id: int, badge: BadgeDef, pet: Pet | None
    ) -> bool:
        condition = badge.condition_json or {}
        condition_type = condition.get("type")
        operator = condition.get("operator", ">=")
        try:
            expected = float(condition.get("value", 0))
        except (TypeError, ValueError):
            return False

        if condition_type == "task_completed_count":
            actual = float(await self.plan.count_completed_tasks(child_id))
        elif condition_type == "pet_stage":
            actual = float(pet.stage) if pet else 0.0
        else:
            return False

        if operator == ">=":
            return actual >= expected
        if operator == ">":
            return actual > expected
        if operator == "==":
            return actual == expected
        return False

    async def summary(self, child_id: int) -> dict:
        pet = await self.pets.get_by_child(child_id)
        default_name = str(await self.config.get("pet.default_name", "宠物"))
        return {
            "name": pet.name if pet else default_name,
            "stage": pet.stage if pet else None,
            "badges_claimed": await self.child_badges.count_claimed(child_id),
            "badges_total": await self.badges.count_active(),
        }
