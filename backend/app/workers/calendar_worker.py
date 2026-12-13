import asyncio
import uuid

from sqlalchemy import select

from app.core.constants import IntegrationProvider
from app.core.database import AsyncSessionLocal
from app.models.task import Task
from app.services.calendar_service import CalendarService
from app.workers.celery_app import celery_app


async def _sync_task_calendar_async(user_id_str: str, task_id_str: str, provider_str: str) -> dict:
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Task).where(Task.id == uuid.UUID(task_id_str)))
        task = res.scalar_one_or_none()
        if not task:
            return {"status": "task_not_found"}
        event = await CalendarService(db).sync_task_deadline_event(
            user_id=uuid.UUID(user_id_str),
            task=task,
            provider=IntegrationProvider(provider_str),
        )
        await db.commit()
        return {"status": "synced" if event else "skipped", "event_id": str(event.id) if event else None}


@celery_app.task(bind=True, max_retries=3, autoretry_for=(Exception,), retry_backoff=True)
def sync_task_to_calendar(self, user_id: str, task_id: str, provider: str) -> dict:
    return asyncio.run(_sync_task_calendar_async(user_id, task_id, provider))
