from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


class TaskSchedulePatchRequest(BaseModel):
    scheduled_start: datetime
    scheduled_end: datetime
    override_conflicts: bool = False


class TimeSlot(BaseModel):
    start_time: datetime
    end_time: datetime
    duration_minutes: int


class DailyPlannerResponse(BaseModel):
    date: date
    timezone: str
    todays_tasks: list[dict]
    overdue_tasks: list[dict]
    blocked_tasks: list[dict]
    upcoming_meetings: list[dict]
    upcoming_reminders: list[dict]
    available_slots: list[TimeSlot]
    available_minutes_total: int


class WeeklyPlannerResponse(BaseModel):
    week_start: date
    week_end: date
    timezone: str
    days: dict[str, list[dict]]
    all_assigned_tasks: list[dict]
    milestones: list[dict]
    friday_deadlines: list[dict]
    upcoming_meetings: list[dict]
    incomplete_deliverables: list[dict]
