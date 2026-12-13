import re
import uuid
from datetime import datetime, time, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    IntegrationProvider,
    MeetingSource,
    MeetingType,
    NotificationType,
    ProcessingStatus,
)
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.permissions import get_team_membership
from app.integrations.google.calendar import GoogleCalendarClient
from app.integrations.microsoft.graph import MicrosoftGraphCalendarClient
from app.models.audit_log import AuditLog, ReminderSchedule
from app.models.integration import Integration
from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant
from app.models.scheduling import CalendarSyncRecord, MeetingInvitation, SchedulingRequest
from app.models.team import Team
from app.models.user import User
from app.repositories.meeting_repository import MeetingRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.user_repository import UserRepository
from app.schemas.scheduling import (
    MeetingCancelRequest,
    MeetingRescheduleRequest,
    MeetingScheduleRequest,
)
from app.services.availability_service import AvailabilityService
from app.services.integration_service import IntegrationService
from app.services.notification_service import NotificationService
from app.utils.datetime_utils import combine_local_to_utc, user_local_date, utc_now
from app.websockets.connection_manager import ws_manager


class SchedulerService:
    """Unified autonomous meeting scheduler for REST, Voice, and AI-detected follow-up meetings."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.meeting_repo = MeetingRepository(db)
        self.team_repo = TeamRepository(db)
        self.user_repo = UserRepository(db)
        self.availability = AvailabilityService(db)
        self.notif_service = NotificationService(db)
        self.integration_service = IntegrationService(db)

    async def schedule_meeting(self, organizer: User, payload: MeetingScheduleRequest) -> dict:
        parsed = await self._resolve_parameters(organizer, payload)
        team_id: Optional[uuid.UUID] = parsed["team_id"]
        participant_ids: list[uuid.UUID] = parsed["participant_ids"]
        start_utc: datetime = parsed["start_time"]
        duration: int = parsed["duration_minutes"]
        end_utc: datetime = start_utc + timedelta(minutes=duration)
        title: str = parsed["title"]

        if team_id:
            await get_team_membership(self.db, team_id, organizer.id)
        if organizer.id not in participant_ids:
            participant_ids.insert(0, organizer.id)

        # Check multi-participant availability
        conflicts = await self.availability.find_conflicts(participant_ids, start_utc, end_utc)
        alternatives: list[dict] = []
        if conflicts:
            alternatives = await self.availability.suggest_alternatives(participant_ids, start_utc, duration)
            if payload.auto_select_alternative and alternatives:
                start_utc = datetime.fromisoformat(alternatives[0]["start_time"])
                end_utc = datetime.fromisoformat(alternatives[0]["end_time"])
                conflicts = []
            else:
                req = SchedulingRequest(
                    organizer_id=organizer.id,
                    team_id=team_id,
                    raw_prompt=payload.prompt,
                    parsed_topic=title,
                    proposed_start=start_utc,
                    proposed_end=end_utc,
                    duration_minutes=duration,
                    timezone=payload.timezone,
                    meeting_type=payload.meeting_type.value,
                    preferred_provider=payload.preferred_provider.value if payload.preferred_provider else None,
                    status="CONFLICT",
                    conflicts=conflicts,
                    alternatives=alternatives,
                )
                self.db.add(req)
                await self.db.flush()
                return {
                    "status": "CONFLICT",
                    "scheduling_request_id": str(req.id),
                    "proposed_start": start_utc.isoformat(),
                    "proposed_end": end_utc.isoformat(),
                    "conflicts": conflicts,
                    "alternatives": alternatives,
                }

        if not payload.confirm:
            req = SchedulingRequest(
                organizer_id=organizer.id,
                team_id=team_id,
                raw_prompt=payload.prompt,
                parsed_topic=title,
                proposed_start=start_utc,
                proposed_end=end_utc,
                duration_minutes=duration,
                timezone=payload.timezone,
                meeting_type=payload.meeting_type.value,
                preferred_provider=payload.preferred_provider.value if payload.preferred_provider else None,
                status="PENDING_CONFIRMATION",
            )
            self.db.add(req)
            await self.db.flush()
            return {
                "status": "PENDING_CONFIRMATION",
                "scheduling_request_id": str(req.id),
                "title": title,
                "proposed_start": start_utc.isoformat(),
                "proposed_end": end_utc.isoformat(),
                "participant_count": len(participant_ids),
            }

        # Confirm: create internal meeting & propagate across all participants
        if not team_id:
            teams = await self.team_repo.list_user_teams(organizer.id)
            if not teams:
                raise BadRequestError("Organizer must belong to a team to schedule a meeting.", code="TEAM_REQUIRED")
            team_id = teams[0].id

        source = (
            payload.preferred_provider.value
            if payload.preferred_provider
            else (MeetingSource.GOOGLE_MEET.value if payload.meeting_type == MeetingType.ONLINE else MeetingSource.MANUAL_UPLOAD.value)
        )
        meeting = Meeting(
            team_id=team_id,
            title=title,
            description=payload.description or (f"Location: {payload.location}" if payload.location else None),
            meeting_type=payload.meeting_type.value,
            source=source,
            started_at=start_utc,
            ended_at=end_utc,
            language=organizer.preferred_language,
            processing_status=ProcessingStatus.CREATED.value,
            created_by=organizer.id,
        )
        await self.meeting_repo.create(meeting)

        # Add participants, invitations, notifications, and 30m/15m reminders
        sync_records: list[CalendarSyncRecord] = []
        for uid in participant_ids:
            u = await self.user_repo.get_by_id(uid)
            if not u:
                continue
            await self.meeting_repo.add_participant(
                MeetingParticipant(
                    meeting_id=meeting.id,
                    user_id=u.id,
                    display_name=u.full_name,
                    is_presenter=(u.id == organizer.id),
                )
            )
            self.db.add(
                MeetingInvitation(
                    meeting_id=meeting.id,
                    user_id=u.id,
                    email=u.email,
                    rsvp_status="ACCEPTED" if u.id == organizer.id else "PENDING",
                )
            )
            await self.notif_service.create_and_dispatch(
                user_id=u.id,
                team_id=team_id,
                notification_type=NotificationType.MEETING_REMINDER,
                title=f"Meeting scheduled: {meeting.title}",
                message=f"'{meeting.title}' is scheduled for {start_utc.isoformat()}.",
                language=u.preferred_language,
                metadata={"meeting_id": str(meeting.id), "event": "meeting.scheduled"},
            )
            for mins_before in (30, 15):
                remind_at = start_utc - timedelta(minutes=mins_before)
                if remind_at > utc_now():
                    self.db.add(
                        ReminderSchedule(
                            user_id=u.id,
                            meeting_id=meeting.id,
                            reminder_type=f"MEETING_{mins_before}M",
                            title=f"Upcoming meeting in {mins_before} mins: {meeting.title}",
                            message=f"'{meeting.title}' starts at {start_utc.isoformat()}.",
                            remind_at=remind_at,
                            dedup_key=f"mtg-{meeting.id}-{u.id}-{mins_before}m",
                        )
                    )

            # Determine external calendar sync status per participant
            provider_str = (
                IntegrationProvider.MICROSOFT.value
                if source == MeetingSource.TEAMS.value
                else IntegrationProvider.GOOGLE.value
            )
            int_res = await self.db.execute(
                select(Integration).where(Integration.user_id == u.id, Integration.provider == provider_str)
            )
            has_auth = int_res.scalar_one_or_none() is not None
            sync_rec = CalendarSyncRecord(
                meeting_id=meeting.id,
                user_id=u.id,
                provider=provider_str,
                sync_status="PENDING" if (has_auth and payload.sync_external) else "NOT_AUTHORIZED",
            )
            self.db.add(sync_rec)
            sync_records.append(sync_rec)

            # Real-time WebSocket broadcast
            await ws_manager.broadcast(
                f"notifications:{u.id}",
                {
                    "event": "meeting.scheduled",
                    "meeting_id": str(meeting.id),
                    "title": meeting.title,
                    "start_time": start_utc.isoformat(),
                },
            )

        # Attempt external calendar creation for organizer if authorized & requested
        if payload.sync_external and sync_records:
            org_rec = next((r for r in sync_records if r.user_id == organizer.id), None)
            if org_rec and org_rec.sync_status == "PENDING":
                await self._attempt_external_sync(organizer.id, meeting, org_rec)

        self.db.add(
            AuditLog(
                user_id=organizer.id,
                team_id=team_id,
                action="MEETING_SCHEDULED",
                resource_type="meeting",
                resource_id=str(meeting.id),
                details={"participant_count": len(participant_ids)},
            )
        )
        await self.db.flush()

        return {
            "status": "SCHEDULED",
            "meeting_id": str(meeting.id),
            "title": meeting.title,
            "start_time": start_utc.isoformat(),
            "end_time": end_utc.isoformat(),
            "participant_count": len(participant_ids),
            "sync_summary": [
                {
                    "user_id": str(r.user_id),
                    "provider": r.provider,
                    "sync_status": r.sync_status,
                    "error_message": r.error_message,
                }
                for r in sync_records
            ],
        }

    async def _attempt_external_sync(
        self, user_id: uuid.UUID, meeting: Meeting, sync_rec: CalendarSyncRecord
    ) -> None:
        sync_rec.attempts += 1
        sync_rec.last_attempt_at = utc_now()
        try:
            provider = IntegrationProvider(sync_rec.provider)
            token = await self.integration_service.get_valid_access_token(user_id, provider)
            if provider == IntegrationProvider.GOOGLE:
                ext = await GoogleCalendarClient(token).create_event(
                    title=meeting.title,
                    start_time=meeting.started_at,  # type: ignore[arg-type]
                    end_time=meeting.ended_at,  # type: ignore[arg-type]
                    description=meeting.description,
                )
                sync_rec.external_event_id = ext.get("id")
                sync_rec.conference_link = ext.get("hangoutLink")
            else:
                ext = await MicrosoftGraphCalendarClient(token).create_event(
                    title=meeting.title,
                    start_time=meeting.started_at,  # type: ignore[arg-type]
                    end_time=meeting.ended_at,  # type: ignore[arg-type]
                    description=meeting.description,
                )
                sync_rec.external_event_id = ext.get("id")
            sync_rec.sync_status = "SYNCED"
        except Exception as exc:
            sync_rec.sync_status = "FAILED"
            sync_rec.error_message = str(exc)[:500]

    async def _resolve_parameters(self, organizer: User, payload: MeetingScheduleRequest) -> dict:
        team_id = payload.team_id
        participant_ids = list(payload.participant_ids)
        title = payload.title
        start_time = payload.start_time
        duration = payload.duration_minutes

        if payload.prompt:
            text = payload.prompt.strip()
            if not title:
                title = text[:80]
            # Parse "tomorrow" and time like "3 PM" / "15:00"
            if not start_time:
                local_date = user_local_date(payload.timezone)
                if "tomorrow" in text.lower() or "ನಾಳೆ" in text:
                    local_date = local_date + timedelta(days=1)
                m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", text.lower())
                hour, minute = 10, 0
                if m:
                    hour = int(m.group(1))
                    minute = int(m.group(2) or 0)
                    ampm = m.group(3)
                    if ampm == "pm" and hour < 12:
                        hour += 12
                    elif ampm == "am" and hour == 12:
                        hour = 0
                start_time = combine_local_to_utc(local_date, time(hour, minute), payload.timezone)

            # Resolve team by name if team_id not explicitly provided
            if not team_id:
                teams = await self.team_repo.list_user_teams(organizer.id)
                for t in teams:
                    if t.name.lower() in text.lower():
                        team_id = t.id
                        break
                if not team_id and teams and ("team" in text.lower() or "member" in text.lower()):
                    team_id = teams[0].id

        if team_id and (payload.include_entire_team or (payload.prompt and not participant_ids)):
            members = await self.team_repo.list_members_with_users(team_id)
            for _, u in members:
                if u.id not in participant_ids:
                    participant_ids.append(u.id)

        if not title:
            raise BadRequestError("Meeting title or natural-language prompt is required.", code="MISSING_TITLE")
        if not start_time:
            raise BadRequestError("Meeting start_time could not be determined.", code="MISSING_START_TIME")

        return {
            "team_id": team_id,
            "participant_ids": participant_ids,
            "title": title,
            "start_time": start_time,
            "duration_minutes": duration,
        }

    async def get_sync_status(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> list[CalendarSyncRecord]:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await get_team_membership(self.db, meeting.team_id, user_id)
        res = await self.db.execute(
            select(CalendarSyncRecord).where(CalendarSyncRecord.meeting_id == meeting_id)
        )
        return list(res.scalars().all())

    async def reschedule_meeting(
        self, meeting_id: uuid.UUID, user: User, payload: MeetingRescheduleRequest
    ) -> Meeting:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await get_team_membership(self.db, meeting.team_id, user.id)

        new_end = payload.new_start_time + timedelta(minutes=payload.duration_minutes)
        participants = await self.meeting_repo.list_participants(meeting_id)
        p_ids = [p.user_id for p in participants if p.user_id is not None]
        conflicts = await self.availability.find_conflicts(
            p_ids, payload.new_start_time, new_end, exclude_meeting_id=meeting.id
        )
        if conflicts:
            raise ConflictError(
                "New meeting time conflicts with participant schedules.",
                code="SCHEDULING_CONFLICT",
                details={"conflicts": conflicts},
            )

        meeting.started_at = payload.new_start_time
        meeting.ended_at = new_end
        for p in participants:
            if p.user_id:
                await self.notif_service.create_and_dispatch(
                    user_id=p.user_id,
                    team_id=meeting.team_id,
                    notification_type=NotificationType.MEETING_REMINDER,
                    title=f"Meeting rescheduled: {meeting.title}",
                    message=f"'{meeting.title}' moved to {payload.new_start_time.isoformat()}.",
                    metadata={"meeting_id": str(meeting.id), "event": "meeting.updated"},
                )
        await self.db.flush()
        return meeting

    async def cancel_meeting(self, meeting_id: uuid.UUID, user: User, payload: MeetingCancelRequest) -> Meeting:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await get_team_membership(self.db, meeting.team_id, user.id)

        meeting.processing_status = "CANCELLED"
        participants = await self.meeting_repo.list_participants(meeting_id)
        for p in participants:
            if p.user_id:
                await self.notif_service.create_and_dispatch(
                    user_id=p.user_id,
                    team_id=meeting.team_id,
                    notification_type=NotificationType.MEETING_REMINDER,
                    title=f"Meeting cancelled: {meeting.title}",
                    message=payload.reason or f"'{meeting.title}' has been cancelled.",
                    metadata={"meeting_id": str(meeting.id), "event": "meeting.cancelled"},
                )
        await self.db.flush()
        return meeting
