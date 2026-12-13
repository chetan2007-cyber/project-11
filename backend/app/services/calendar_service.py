import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import IntegrationProvider, SyncStatus
from app.integrations.google.calendar import GoogleCalendarClient
from app.integrations.microsoft.graph import MicrosoftGraphCalendarClient
from app.models.calendar_event import CalendarEvent
from app.models.task import Task
from app.services.integration_service import IntegrationService
from app.utils.datetime_utils import utc_now


class CalendarService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.integration_service = IntegrationService(db)

    async def sync_task_deadline_event(
        self,
        user_id: uuid.UUID,
        task: Task,
        provider: IntegrationProvider,
    ) -> Optional[CalendarEvent]:
        if not task.deadline and not task.scheduled_start:
            return None

        start_dt = task.scheduled_start or task.deadline
        end_dt = task.scheduled_end or task.deadline
        assert start_dt is not None and end_dt is not None

        # Idempotent check: avoid duplicate calendar events for the same task & provider
        existing_res = await self.db.execute(
            select(CalendarEvent).where(
                CalendarEvent.user_id == user_id,
                CalendarEvent.task_id == task.id,
                CalendarEvent.provider == provider.value,
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing and existing.sync_status == SyncStatus.SYNCED.value:
            return existing

        access_token = await self.integration_service.get_valid_access_token(user_id, provider)
        if provider == IntegrationProvider.GOOGLE:
            ext = await GoogleCalendarClient(access_token).create_event(
                title=f"[HuddlePilot] {task.title}",
                start_time=start_dt,
                end_time=end_dt,
                description=task.description,
            )
            ext_id = ext.get("id")
        else:
            ext = await MicrosoftGraphCalendarClient(access_token).create_event(
                title=f"[HuddlePilot] {task.title}",
                start_time=start_dt,
                end_time=end_dt,
                description=task.description,
            )
            ext_id = ext.get("id")

        event = existing or CalendarEvent(
            user_id=user_id,
            team_id=task.team_id,
            task_id=task.id,
            provider=provider.value,
            title=task.title,
            description=task.description,
            start_time=start_dt,
            end_time=end_dt,
        )
        event.external_event_id = ext_id
        event.sync_status = SyncStatus.SYNCED.value
        event.last_synced_at = utc_now()
        self.db.add(event)
        await self.db.flush()
        return event
