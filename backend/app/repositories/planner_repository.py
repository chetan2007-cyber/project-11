import uuid
from datetime import datetime
from typing import Sequence

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ReviewStatus, TaskStatus
from app.models.audit_log import ReminderSchedule
from app.models.calendar_event import CalendarEvent
from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant
from app.models.task import Task
from app.models.task_assignment import TaskAssignment


class PlannerRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_user_approved_tasks(self, user_id: uuid.UUID) -> Sequence[Task]:
        assigned_subq = select(TaskAssignment.task_id).where(TaskAssignment.user_id == user_id)
        stmt = (
            select(Task)
            .where(
                or_(Task.primary_assignee_id == user_id, Task.id.in_(assigned_subq)),
                Task.review_status == ReviewStatus.APPROVED.value,
                Task.status != TaskStatus.CANCELLED.value,
            )
            .order_by(Task.deadline.asc().nulls_last(), Task.created_at.asc())
        )
        return (await self.db.execute(stmt)).scalars().all()

    async def get_user_calendar_events(
        self, user_id: uuid.UUID, start_utc: datetime, end_utc: datetime
    ) -> Sequence[CalendarEvent]:
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.user_id == user_id,
                CalendarEvent.start_time < end_utc,
                CalendarEvent.end_time > start_utc,
            )
            .order_by(CalendarEvent.start_time.asc())
        )
        return (await self.db.execute(stmt)).scalars().all()

    async def get_user_meetings_in_range(
        self, user_id: uuid.UUID, start_utc: datetime, end_utc: datetime
    ) -> Sequence[Meeting]:
        part_subq = select(MeetingParticipant.meeting_id).where(MeetingParticipant.user_id == user_id)
        stmt = (
            select(Meeting)
            .where(
                or_(Meeting.created_by == user_id, Meeting.id.in_(part_subq)),
                Meeting.started_at.is_not(None),
                Meeting.started_at >= start_utc,
                Meeting.started_at <= end_utc,
            )
            .order_by(Meeting.started_at.asc())
        )
        return (await self.db.execute(stmt)).scalars().all()

    async def get_user_reminders_in_range(
        self, user_id: uuid.UUID, start_utc: datetime, end_utc: datetime
    ) -> Sequence[ReminderSchedule]:
        stmt = (
            select(ReminderSchedule)
            .where(
                ReminderSchedule.user_id == user_id,
                ReminderSchedule.is_sent.is_(False),
                ReminderSchedule.remind_at >= start_utc,
                ReminderSchedule.remind_at <= end_utc,
            )
            .order_by(ReminderSchedule.remind_at.asc())
        )
        return (await self.db.execute(stmt)).scalars().all()
