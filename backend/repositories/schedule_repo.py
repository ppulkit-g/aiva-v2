from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.schedule import ScheduledCall


class ScheduleRepo:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, schedule: ScheduledCall) -> ScheduledCall:
        self.db.add(schedule)
        await self.db.commit()
        await self.db.refresh(schedule)
        return schedule

    async def list_for_user(self, user_id: str) -> list[ScheduledCall]:
        stmt = (
            select(ScheduledCall)
            .where(ScheduledCall.user_id == user_id)
            .order_by(ScheduledCall.created_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def list_all(self) -> list[ScheduledCall]:
        return list((await self.db.execute(select(ScheduledCall))).scalars().all())

    async def delete_for_user(self, schedule_id: str, user_id: str) -> bool:
        stmt = select(ScheduledCall).where(
            ScheduledCall.id == schedule_id, ScheduledCall.user_id == user_id
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if not row:
            return False
        await self.db.delete(row)
        await self.db.commit()
        return True

    async def mark_daily_run(self, schedule_id: str, date_str: str) -> None:
        row = await self.db.get(ScheduledCall, schedule_id)
        if row:
            row.last_run_date = date_str
            await self.db.commit()

    async def delete_by_id(self, schedule_id: str) -> None:
        row = await self.db.get(ScheduledCall, schedule_id)
        if row:
            await self.db.delete(row)
            await self.db.commit()