import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import get_current_user
from backend.core.database import get_db
from backend.models.schedule import ScheduledCall
from backend.models.user import User
from backend.repositories.schedule_repo import ScheduleRepo

router = APIRouter(prefix="/schedules", tags=["schedules"])


class OnceScheduleRequest(BaseModel):
    agent_id: str = "chief-of-staff"
    device_id: Optional[str] = None
    run_at: datetime
    reason: str = "Scheduled check-in"


class DailyScheduleRequest(BaseModel):
    agent_id: str = "chief-of-staff"
    device_id: Optional[str] = None
    time_of_day: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    reason: str = "Daily briefing"


@router.get("")
async def list_schedules(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await ScheduleRepo(db).list_for_user(user.id)
    return [
        {
            "id": r.id,
            "agent_id": r.agent_id,
            "repeat": r.repeat,
            "run_at": r.run_at.isoformat() if r.run_at else None,
            "time_of_day": r.time_of_day,
            "reason": r.reason,
        }
        for r in rows
    ]


@router.post("/once")
async def create_once_schedule(
    payload: OnceScheduleRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row = ScheduledCall(
        id=uuid.uuid4().hex[:8],
        user_id=user.id,
        agent_id=payload.agent_id,
        device_id=payload.device_id,
        repeat="once",
        run_at=payload.run_at,
        reason=payload.reason,
    )
    created = await ScheduleRepo(db).create(row)
    return {"status": "scheduled", "id": created.id}


@router.post("/daily")
async def create_daily_schedule(
    payload: DailyScheduleRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now()
    hour, minute = map(int, payload.time_of_day.split(":"))
    today_due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    row = ScheduledCall(
        id=uuid.uuid4().hex[:8],
        user_id=user.id,
        agent_id=payload.agent_id,
        device_id=payload.device_id,
        repeat="daily",
        time_of_day=payload.time_of_day,
        reason=payload.reason,
        last_run_date=now.date().isoformat() if now >= today_due else None,
    )
    created = await ScheduleRepo(db).create(row)
    return {"status": "scheduled_daily", "id": created.id}


@router.delete("/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await ScheduleRepo(db).delete_for_user(schedule_id, user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return {"status": "deleted", "id": schedule_id}