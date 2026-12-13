import uuid
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import NotificationType, TaskStatus
from app.models.audit_log import ReminderSchedule
from app.models.notification import Notification
from app.models.user import User
from app.services.notification_service import NotificationService
from app.services.planner_service import PlannerService
from app.utils.datetime_utils import to_user_timezone, user_local_date, utc_now


class ReminderService:
    """Proactive automation engine for Morning Briefings, Meeting Reminders, Pre-Logoff Warnings, and Weekly Wrap-Ups."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.notif_service = NotificationService(db)
        self.planner_service = PlannerService(db)

    async def generate_morning_briefing(self, user: User, force: bool = False) -> Optional[Notification]:
        local_today = user_local_date(user.timezone)
        if not force and local_today.weekday() not in (user.working_days or [0, 1, 2, 3, 4]):
            return None

        dedup_tag = f"morning-briefing-{user.id}-{local_today.isoformat()}"
        if not force:
            existing = await self.db.execute(
                select(ReminderSchedule).where(ReminderSchedule.dedup_key == dedup_tag)
            )
            if existing.scalar_one_or_none():
                return None

        daily = await self.planner_service.get_daily_planner(user, local_today)
        is_kn = user.preferred_language == "kn"
        task_count = len(daily.todays_tasks)
        overdue_count = len(daily.overdue_tasks)
        meeting_count = len(daily.upcoming_meetings)

        if is_kn:
            title = f"ಶುಭೋದಯ {user.full_name}!"
            msg = f"ಇವತ್ತು ನಿಮಗೆ {task_count} ಕೆಲಸಗಳು, {overdue_count} ಬಾಕಿ ಕೆಲಸಗಳು ಮತ್ತು {meeting_count} ಮೀಟಿಂಗ್‌ಗಳಿವೆ."
        else:
            title = f"Good morning, {user.full_name}!"
            msg = f"Today you have {task_count} tasks, {overdue_count} overdue items, and {meeting_count} upcoming meetings."

        self.db.add(
            ReminderSchedule(
                user_id=user.id,
                reminder_type="MORNING_BRIEFING",
                title=title,
                message=msg,
                remind_at=utc_now(),
                is_sent=True,
                sent_at=utc_now(),
                dedup_key=dedup_tag if not force else None,
            )
        )
        return await self.notif_service.create_and_dispatch(
            user_id=user.id,
            notification_type=NotificationType.MORNING_BRIEFING,
            title=title,
            message=msg,
            language=user.preferred_language,
            metadata={"date": local_today.isoformat(), "task_count": task_count},
        )

    async def generate_pre_logoff_warning(self, user: User) -> Optional[Notification]:
        local_now = to_user_timezone(utc_now(), user.timezone)
        local_today = local_now.date()
        if local_today.weekday() not in (user.working_days or [0, 1, 2, 3, 4]):
            return None

        dedup_tag = f"pre-logoff-{user.id}-{local_today.isoformat()}"
        existing = await self.db.execute(
            select(ReminderSchedule).where(ReminderSchedule.dedup_key == dedup_tag)
        )
        if existing.scalar_one_or_none():
            return None

        daily = await self.planner_service.get_daily_planner(user, local_today)
        incomplete = [t for t in daily.todays_tasks if t["status"] != TaskStatus.COMPLETED.value]
        title = "Pre-Logoff Task Summary"
        msg = (
            f"1 hour before log-off: {len(incomplete)} tasks open today, "
            f"{len(daily.overdue_tasks)} overdue, {len(daily.blocked_tasks)} blocked."
        )
        self.db.add(
            ReminderSchedule(
                user_id=user.id,
                reminder_type="PRE_LOGOFF_WARNING",
                title=title,
                message=msg,
                remind_at=utc_now(),
                is_sent=True,
                sent_at=utc_now(),
                dedup_key=dedup_tag,
            )
        )
        return await self.notif_service.create_and_dispatch(
            user_id=user.id,
            notification_type=NotificationType.PRE_LOGOFF_WARNING,
            title=title,
            message=msg,
            language=user.preferred_language,
        )

    async def generate_weekly_wrap_up(self, user: User) -> Optional[Notification]:
        local_today = user_local_date(user.timezone)
        working_days = user.working_days or [0, 1, 2, 3, 4]
        if not working_days or local_today.weekday() != max(working_days):
            return None

        dedup_tag = f"weekly-wrap-{user.id}-{local_today.isoformat()}"
        existing = await self.db.execute(
            select(ReminderSchedule).where(ReminderSchedule.dedup_key == dedup_tag)
        )
        if existing.scalar_one_or_none():
            return None

        weekly = await self.planner_service.get_weekly_planner(user, local_today)
        completed_count = sum(1 for t in weekly.all_assigned_tasks if t["status"] == TaskStatus.COMPLETED.value)
        incomplete_count = len(weekly.incomplete_deliverables)
        title = "End-of-Week Wrap-Up"
        msg = f"Weekly summary: {completed_count} tasks completed, {incomplete_count} deliverables remaining."

        self.db.add(
            ReminderSchedule(
                user_id=user.id,
                reminder_type="WEEKLY_WRAP_UP",
                title=title,
                message=msg,
                remind_at=utc_now(),
                is_sent=True,
                sent_at=utc_now(),
                dedup_key=dedup_tag,
            )
        )
        return await self.notif_service.create_and_dispatch(
            user_id=user.id,
            notification_type=NotificationType.WEEKLY_WRAP_UP,
            title=title,
            message=msg,
            language=user.preferred_language,
            metadata={"completed": completed_count, "incomplete": incomplete_count},
        )
