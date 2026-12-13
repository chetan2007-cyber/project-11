import asyncio
import uuid

from app.core.constants import NotificationType
from app.core.database import AsyncSessionLocal
from app.services.notification_service import NotificationService
from app.workers.celery_app import celery_app


async def _send_notification_async(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    language: str = "en",
) -> str:
    async with AsyncSessionLocal() as db:
        notif = await NotificationService(db).create_and_dispatch(
            user_id=uuid.UUID(user_id),
            notification_type=NotificationType(notification_type),
            title=title,
            message=message,
            language=language,
        )
        await db.commit()
        return str(notif.id)


@celery_app.task(bind=True, max_retries=3, autoretry_for=(Exception,), retry_backoff=True)
def send_notification_task(
    self,
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    language: str = "en",
) -> str:
    return asyncio.run(_send_notification_async(user_id, notification_type, title, message, language))
