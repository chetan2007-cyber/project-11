import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calendar_event import CalendarEvent
from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


class AvailabilityService:
    """Checks internal HuddlePilot calendar events and meetings across multiple participants."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def find_conflicts(
        self,
        participant_ids: list[uuid.UUID],
        start_utc: datetime,
        end_utc: datetime,
        exclude_meeting_id: uuid.UUID | None = None,
    ) -> list[dict]:
        start_utc = _ensure_utc(start_utc)
        end_utc = _ensure_utc(end_utc)
        if not participant_ids:
            return []

        conflicts: list[dict] = []

        # 1. Check internal CalendarEvents
        ev_res = await self.db.execute(
            select(CalendarEvent).where(
                CalendarEvent.user_id.in_(participant_ids),
                CalendarEvent.start_time < end_utc,
                CalendarEvent.end_time > start_utc,
            )
        )
        for ev in ev_res.scalars().all():
            conflicts.append(
                {
                    "user_id": str(ev.user_id),
                    "source": "calendar_event",
                    "title": ev.title,
                    "start_time": ev.start_time.isoformat(),
                    "end_time": ev.end_time.isoformat(),
                }
            )

        # 2. Check scheduled Meetings where participants are invited
        part_res = await self.db.execute(
            select(MeetingParticipant.meeting_id, MeetingParticipant.user_id).where(
                MeetingParticipant.user_id.in_(participant_ids)
            )
        )
        meeting_to_users: dict[uuid.UUID, list[uuid.UUID]] = {}
        for mid, uid in part_res.all():
            if exclude_meeting_id and mid == exclude_meeting_id:
                continue
            if uid is not None:
                meeting_to_users.setdefault(mid, []).append(uid)

        if meeting_to_users:
            m_res = await self.db.execute(
                select(Meeting).where(
                    Meeting.id.in_(list(meeting_to_users.keys())),
                    Meeting.started_at.is_not(None),
                    Meeting.processing_status != "CANCELLED",
                )
            )
            for m in m_res.scalars().all():
                m_start = _ensure_utc(m.started_at)
                m_end = _ensure_utc(m.ended_at) if m.ended_at else (m_start + timedelta(minutes=30))
                if m_start < end_utc and m_end > start_utc:
                    for uid in meeting_to_users.get(m.id, []):
                        conflicts.append(
                            {
                                "user_id": str(uid),
                                "source": "meeting",
                                "meeting_id": str(m.id),
                                "title": m.title,
                                "start_time": m_start.isoformat(),
                                "end_time": m_end.isoformat(),
                            }
                        )

        return conflicts

    async def suggest_alternatives(
        self,
        participant_ids: list[uuid.UUID],
        desired_start: datetime,
        duration_minutes: int,
        max_suggestions: int = 3,
    ) -> list[dict]:
        suggestions: list[dict] = []
        cursor = desired_start + timedelta(minutes=30)
        for _ in range(24):  # search next 12 hours in 30-min increments
            cand_end = cursor + timedelta(minutes=duration_minutes)
            conflicts = await self.find_conflicts(participant_ids, cursor, cand_end)
            if not conflicts:
                suggestions.append(
                    {
                        "start_time": cursor.isoformat(),
                        "end_time": cand_end.isoformat(),
                        "duration_minutes": duration_minutes,
                    }
                )
                if len(suggestions) >= max_suggestions:
                    break
            cursor += timedelta(minutes=30)
        return suggestions
