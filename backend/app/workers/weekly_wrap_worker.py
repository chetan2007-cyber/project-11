import asyncio

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.services.reminder_service import ReminderService
from app.workers.celery_app import celery_app


async def _run_weekly_wrapups_async() -> int:
    sent = 0
    async with AsyncSessionLocal() as db:
        users = (await db.execute(select(User).where(User.is_active.is_(True)))).scalars().all()
        svc = ReminderService(db)
        for u in users:
            notif = await svc.generate_weekly_wrap_up(u)
            if notif:
                sent += 1
        await db.commit()
    return sent


@celery_app.task(bind=True, max_retries=2)
def run_weekly_wrapups(self) -> int:
    return asyncio.run(_run_weekly_wrapups_async())
