import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.services.reminder_service import ReminderService
from app.utils.datetime_utils import to_user_timezone, utc_now
from app.workers.celery_app import celery_app


async def _run_morning_briefings_async() -> int:
    sent = 0
    async with AsyncSessionLocal() as db:
        users = (await db.execute(select(User).where(User.is_active.is_(True)))).scalars().all()
        svc = ReminderService(db)
        for u in users:
            local_now = to_user_timezone(utc_now(), u.timezone)
            if local_now.time() >= u.shift_start_time:
                notif = await svc.generate_morning_briefing(u)
                if notif:
                    sent += 1
        await db.commit()
    return sent


async def _run_pre_logoff_warnings_async() -> int:
    sent = 0
    async with AsyncSessionLocal() as db:
        users = (await db.execute(select(User).where(User.is_active.is_(True)))).scalars().all()
        svc = ReminderService(db)
        for u in users:
            local_now = to_user_timezone(utc_now(), u.timezone)
            logoff_dt = datetime.combine(local_now.date(), u.logoff_time, tzinfo=local_now.tzinfo)
            warning_dt = logoff_dt - timedelta(hours=1)
            if warning_dt <= local_now < logoff_dt:
                notif = await svc.generate_pre_logoff_warning(u)
                if notif:
                    sent += 1
        await db.commit()
    return sent


@celery_app.task(bind=True, max_retries=2)
def run_morning_briefings(self) -> int:
    return asyncio.run(_run_morning_briefings_async())


@celery_app.task(bind=True, max_retries=2)
def run_pre_logoff_warnings(self) -> int:
    return asyncio.run(_run_pre_logoff_warnings_async())
