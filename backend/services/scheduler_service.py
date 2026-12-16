from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from backend.core.database import async_session_maker
from backend.repositories.schedule_repo import ScheduleRepo
from backend.services.call_service import CallService


class SchedulerService:
    def __init__(self) -> None:
        self._scheduler = AsyncIOScheduler()

    def start(self) -> None:
        self._scheduler.add_job(
            self._check_due_calls,
            trigger="interval",
            seconds=10,
            id="aiva_call_poller",
            replace_existing=True,
        )
        self._scheduler.start()
        print("[SCHEDULER] Started (polling every 10s)", flush=True)

    def shutdown(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            print("[SCHEDULER] Stopped", flush=True)

    async def _check_due_calls(self) -> None:
        async with async_session_maker() as db:
            schedule_repo = ScheduleRepo(db)
            call_service = CallService(db)
            jobs = await schedule_repo.list_all()

            now_local = datetime.now()
            now_utc = datetime.now(timezone.utc)
            today_str = now_local.date().isoformat()

            for job in jobs:
                try:
                    if job.repeat == "daily" and job.time_of_day:
                        hour, minute = map(int, job.time_of_day.split(":"))
                        today_due = now_local.replace(
                            hour=hour, minute=minute, second=0, microsecond=0
                        )
                        if now_local >= today_due and job.last_run_date != today_str:
                            await call_service.ring_user(
                                user_id=job.user_id,
                                agent_id=job.agent_id,
                                device_id=job.device_id,
                                reason=job.reason,
                            )
                            await schedule_repo.mark_daily_run(job.id, today_str)
                            print(f"[SCHEDULER] Triggered daily job {job.id}", flush=True)

                    elif job.repeat == "once" and job.run_at:
                        due = job.run_at
                        if due.tzinfo is None:
                            due = due.replace(tzinfo=timezone.utc)
                        if now_utc >= due:
                            await call_service.ring_user(
                                user_id=job.user_id,
                                agent_id=job.agent_id,
                                device_id=job.device_id,
                                reason=job.reason,
                            )
                            await schedule_repo.delete_by_id(job.id)
                            print(f"[SCHEDULER] Triggered one-off job {job.id}", flush=True)
                except Exception as exc:
                    print(f"[SCHEDULER_ERROR] Job {job.id}: {exc}", flush=True)


scheduler_service = SchedulerService()