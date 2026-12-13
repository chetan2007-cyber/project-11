import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import TaskStatus, TaskType
from app.core.exceptions import BadRequestError, ConflictError
from app.models.task import Task
from app.models.user import User
from app.repositories.planner_repository import PlannerRepository
from app.schemas.planner import (
    DailyPlannerResponse,
    TaskSchedulePatchRequest,
    TimeSlot,
    WeeklyPlannerResponse,
)
from app.schemas.task import TaskResponse
from app.services.task_service import TaskService
from app.utils.datetime_utils import (
    combine_local_to_utc,
    to_user_timezone,
    user_local_date,
    utc_now,
    week_bounds_utc,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


class PlannerService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = PlannerRepository(db)
        self.task_service = TaskService(db)

    async def get_daily_planner(self, user: User, target_date: Optional[date] = None) -> DailyPlannerResponse:
        local_date = target_date or user_local_date(user.timezone)
        day_start_utc = combine_local_to_utc(local_date, time.min, user.timezone)
        day_end_utc = combine_local_to_utc(local_date, time(23, 59, 59), user.timezone)
        shift_start_utc = combine_local_to_utc(local_date, user.shift_start_time, user.timezone)
        logoff_utc = combine_local_to_utc(local_date, user.logoff_time, user.timezone)

        all_tasks = await self.repo.get_user_approved_tasks(user.id)
        events = await self.repo.get_user_calendar_events(user.id, day_start_utc, day_end_utc)
        meetings = await self.repo.get_user_meetings_in_range(user.id, day_start_utc, day_end_utc)
        reminders = await self.repo.get_user_reminders_in_range(user.id, day_start_utc, day_end_utc)

        now = utc_now()
        todays_tasks: list[dict] = []
        overdue_tasks: list[dict] = []
        blocked_tasks: list[dict] = []

        for t in all_tasks:
            t_dict = TaskResponse.model_validate(t).model_dump(mode="json")
            comp_at = _ensure_utc(t.completed_at) if t.completed_at else None
            deadline_dt = _ensure_utc(t.deadline) if t.deadline else None
            sched_start = _ensure_utc(t.scheduled_start) if t.scheduled_start else None

            if t.status == TaskStatus.BLOCKED.value:
                blocked_tasks.append(t_dict)
                continue
            if t.status == TaskStatus.COMPLETED.value:
                if comp_at and day_start_utc <= comp_at <= day_end_utc:
                    todays_tasks.append(t_dict)
                continue

            if deadline_dt and deadline_dt < now and deadline_dt < day_start_utc:
                overdue_tasks.append(t_dict)
            elif (
                (sched_start and day_start_utc <= sched_start <= day_end_utc)
                or (deadline_dt and day_start_utc <= deadline_dt <= day_end_utc)
                or (sched_start is None and deadline_dt is None)
            ):
                todays_tasks.append(t_dict)

        busy_intervals: list[tuple[datetime, datetime]] = [
            (_ensure_utc(e.start_time), _ensure_utc(e.end_time)) for e in events
        ]
        for t in all_tasks:
            if t.scheduled_start and t.scheduled_end:
                ss = _ensure_utc(t.scheduled_start)
                se = _ensure_utc(t.scheduled_end)
                if ss < logoff_utc and se > shift_start_utc:
                    busy_intervals.append((ss, se))

        slots = self._compute_free_slots(shift_start_utc, logoff_utc, busy_intervals)
        total_avail = sum(s.duration_minutes for s in slots)

        return DailyPlannerResponse(
            date=local_date,
            timezone=user.timezone,
            todays_tasks=todays_tasks,
            overdue_tasks=overdue_tasks,
            blocked_tasks=blocked_tasks,
            upcoming_meetings=[
                {
                    "id": str(m.id),
                    "title": m.title,
                    "started_at": m.started_at.isoformat() if m.started_at else None,
                    "meeting_type": m.meeting_type,
                }
                for m in meetings
            ],
            upcoming_reminders=[
                {
                    "id": str(r.id),
                    "title": r.title,
                    "remind_at": r.remind_at.isoformat(),
                    "reminder_type": r.reminder_type,
                }
                for r in reminders
            ],
            available_slots=slots,
            available_minutes_total=total_avail,
        )

    async def get_weekly_planner(self, user: User, reference_date: Optional[date] = None) -> WeeklyPlannerResponse:
        ref = reference_date or user_local_date(user.timezone)
        monday = ref - timedelta(days=ref.weekday())
        sunday = monday + timedelta(days=6)
        start_utc, end_utc = week_bounds_utc(ref, user.timezone)

        all_tasks = await self.repo.get_user_approved_tasks(user.id)
        meetings = await self.repo.get_user_meetings_in_range(user.id, start_utc, end_utc)

        days: dict[str, list[dict]] = {
            (monday + timedelta(days=i)).isoformat(): [] for i in range(7)
        }
        all_assigned: list[dict] = []
        milestones: list[dict] = []
        friday_deadlines: list[dict] = []
        incomplete: list[dict] = []

        friday_date = monday + timedelta(days=4)

        for t in all_tasks:
            t_dict = TaskResponse.model_validate(t).model_dump(mode="json")
            all_assigned.append(t_dict)
            if t.task_type == TaskType.MILESTONE.value:
                milestones.append(t_dict)
            if t.status != TaskStatus.COMPLETED.value:
                incomplete.append(t_dict)

            anchor = t.scheduled_start or t.deadline
            if anchor:
                local_anchor = to_user_timezone(anchor, user.timezone).date()
                key = local_anchor.isoformat()
                if key in days:
                    days[key].append(t_dict)
                if t.deadline and to_user_timezone(t.deadline, user.timezone).date() == friday_date:
                    friday_deadlines.append(t_dict)

        return WeeklyPlannerResponse(
            week_start=monday,
            week_end=sunday,
            timezone=user.timezone,
            days=days,
            all_assigned_tasks=all_assigned,
            milestones=milestones,
            friday_deadlines=friday_deadlines,
            upcoming_meetings=[
                {
                    "id": str(m.id),
                    "title": m.title,
                    "started_at": m.started_at.isoformat() if m.started_at else None,
                }
                for m in meetings
            ],
            incomplete_deliverables=incomplete,
        )

    async def get_upcoming(self, user: User, days: int = 7) -> list[dict]:
        start_utc = utc_now()
        end_utc = start_utc + timedelta(days=days)
        tasks = await self.repo.get_user_approved_tasks(user.id)
        return [
            TaskResponse.model_validate(t).model_dump(mode="json")
            for t in tasks
            if t.status != TaskStatus.COMPLETED.value
            and ((t.deadline and start_utc <= t.deadline <= end_utc) or (t.scheduled_start and start_utc <= t.scheduled_start <= end_utc))
        ]

    async def get_availability(self, user: User, target_date: Optional[date] = None) -> dict:
        daily = await self.get_daily_planner(user, target_date)
        return {
            "date": daily.date.isoformat(),
            "timezone": daily.timezone,
            "available_slots": [s.model_dump(mode="json") for s in daily.available_slots],
            "available_minutes_total": daily.available_minutes_total,
        }

    async def schedule_task(
        self,
        user: User,
        task_id: uuid.UUID,
        payload: TaskSchedulePatchRequest,
    ) -> Task:
        if payload.scheduled_end <= payload.scheduled_start:
            raise BadRequestError("scheduled_end must be after scheduled_start.", code="INVALID_SCHEDULE_WINDOW")

        task = await self.task_service.get_task_authorized(task_id, user.id)
        if task.status == TaskStatus.BLOCKED.value:
            raise ConflictError("Cannot schedule a blocked task before prerequisites complete.", code="TASK_BLOCKED")

        # Check conflicts with existing calendar events (never silently move existing events)
        if not payload.override_conflicts:
            conflicts = await self.repo.get_user_calendar_events(
                user.id, payload.scheduled_start, payload.scheduled_end
            )
            if conflicts:
                raise ConflictError(
                    "Schedule conflicts with an existing calendar event. Set override_conflicts=true to proceed.",
                    code="CALENDAR_CONFLICT",
                    details={"conflicting_events": [c.title for c in conflicts]},
                )

        task.scheduled_start = payload.scheduled_start
        task.scheduled_end = payload.scheduled_end
        task.version += 1
        await self.db.flush()
        return task

    def _compute_free_slots(
        self,
        window_start: datetime,
        window_end: datetime,
        busy: list[tuple[datetime, datetime]],
    ) -> list[TimeSlot]:
        if window_end <= window_start:
            return []
        merged: list[tuple[datetime, datetime]] = []
        for s, e in sorted(busy, key=lambda x: x[0]):
            clamped_s = max(s, window_start)
            clamped_e = min(e, window_end)
            if clamped_e <= clamped_s:
                continue
            if not merged or clamped_s > merged[-1][1]:
                merged.append((clamped_s, clamped_e))
            else:
                merged[-1] = (merged[-1][0], max(merged[-1][1], clamped_e))

        slots: list[TimeSlot] = []
        cursor = window_start
        for bs, be in merged:
            if bs > cursor:
                mins = int((bs - cursor).total_seconds() // 60)
                if mins >= 15:
                    slots.append(TimeSlot(start_time=cursor, end_time=bs, duration_minutes=mins))
            cursor = max(cursor, be)
        if window_end > cursor:
            mins = int((window_end - cursor).total_seconds() // 60)
            if mins >= 15:
                slots.append(TimeSlot(start_time=cursor, end_time=window_end, duration_minutes=mins))
        return slots
