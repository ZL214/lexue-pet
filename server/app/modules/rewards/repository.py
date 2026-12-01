from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import PointLedger

SHANGHAI_OFFSET = timedelta(hours=8)


def shanghai_day_bounds_utc(day: date) -> tuple[datetime, datetime]:
    start_shanghai = datetime.combine(day, time.min)
    start_utc = start_shanghai - SHANGHAI_OFFSET
    return start_utc, start_utc + timedelta(days=1)


class PointLedgerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_idempotency_key(self, key: str) -> PointLedger | None:
        return await self.session.scalar(
            select(PointLedger).where(PointLedger.idempotency_key == key)
        )

    async def get_balance(self, child_id: int) -> int:
        total = await self.session.scalar(
            select(func.coalesce(func.sum(PointLedger.change_amount), 0)).where(
                PointLedger.child_id == child_id
            )
        )
        return int(total or 0)

    async def sum_positive_between(
        self, child_id: int, start_utc: datetime, end_utc: datetime
    ) -> int:
        total = await self.session.scalar(
            select(func.coalesce(func.sum(PointLedger.change_amount), 0)).where(
                PointLedger.child_id == child_id,
                PointLedger.change_amount > 0,
                PointLedger.created_at >= start_utc,
                PointLedger.created_at < end_utc,
            )
        )
        return int(total or 0)

    async def list_by_child(
        self, child_id: int, offset: int, limit: int
    ) -> list[PointLedger]:
        result = await self.session.scalars(
            select(PointLedger)
            .where(PointLedger.child_id == child_id)
            .order_by(PointLedger.created_at.desc(), PointLedger.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.all())

    async def count_by_child(self, child_id: int) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(PointLedger)
            .where(PointLedger.child_id == child_id)
        )
        return int(count or 0)

    async def list_between(
        self,
        child_id: int,
        start_utc: datetime | None,
        end_utc: datetime | None,
    ) -> list[PointLedger]:
        stmt = select(PointLedger).where(PointLedger.child_id == child_id)
        if start_utc is not None:
            stmt = stmt.where(PointLedger.created_at >= start_utc)
        if end_utc is not None:
            stmt = stmt.where(PointLedger.created_at < end_utc)
        result = await self.session.scalars(
            stmt.order_by(PointLedger.created_at.desc(), PointLedger.id.desc())
        )
        return list(result.all())

    def add(self, ledger: PointLedger) -> None:
        self.session.add(ledger)
