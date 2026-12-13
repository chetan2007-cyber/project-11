import asyncio
from sqlalchemy import select

from app.core.constants import NotificationType
from app.core.database import AsyncSessionLocal
from app.models.audit_log import ReminderSchedule
from app.services.notification_service import NotificationService
from app.utils.datetime_utils import utc_now
from app.workers.celery_app import celery_app


async def _dispatch_due_reminders_async() -> int:
    now = utc_now()
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(ReminderSchedule).where(
                ReminderSchedule.is_sent.is_(False),
                ReminderSchedule.remind_at <= now,
            )
        )
        due = list(res.scalars().all())
        notif_svc = NotificationService(db)
        for rem in due:
            await notif_svc.create_and_dispatch(
                user_id=rem.user_id,
                notification_type=NotificationType.MEETING_REMINDER,
                title=rem.title,
                message=rem.message,
                metadata={"reminder_id": str(rem.id)},
            )
            rem.is_sent = True
            rem.sent_at = now
        await db.commit()
        return len(due)


@celery_app.task(bind=True, max_retries=3, autoretry_for=(Exception,), retry_backoff=True)
def dispatch_due_reminders(self) -> int:
    return asyncio.run(_dispatch_due_reminders_async())
