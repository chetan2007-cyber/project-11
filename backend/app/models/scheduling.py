import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, GUID, JSONType
from app.utils.datetime_utils import utc_now


class MeetingInvitation(Base):
    __tablename__ = "meeting_invitations"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    rsvp_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    invited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("meeting_id", "email", name="uq_meeting_invitation_email"),
        Index("ix_meeting_invitations_user", "user_id"),
    )


class ExternalEventMapping(Base):
    __tablename__ = "external_event_mappings"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    calendar_event_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("calendar_events.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    external_event_id: Mapped[str] = mapped_column(String(255), nullable=False)
    etag: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sync_direction: Mapped[str] = mapped_column(String(16), default="OUTBOUND", nullable=False)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("provider", "external_event_id", name="uq_ext_mapping_provider_id"),
    )


class SchedulingRequest(Base):
    __tablename__ = "scheduling_requests"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    organizer_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    raw_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_topic: Mapped[str] = mapped_column(String(255), nullable=False)
    proposed_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    proposed_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    meeting_type: Mapped[str] = mapped_column(String(32), default="ONLINE", nullable=False)
    preferred_provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING_CONFIRMATION", nullable=False)
    conflicts: Mapped[Optional[list]] = mapped_column(JSONType, nullable=True)
    alternatives: Mapped[Optional[list]] = mapped_column(JSONType, nullable=True)
    created_meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class CalendarSyncRecord(Base):
    __tablename__ = "calendar_sync_records"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    sync_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    external_event_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    conference_link: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("meeting_id", "user_id", "provider", name="uq_cal_sync_meeting_user_provider"),
        Index("ix_cal_sync_meeting_status", "meeting_id", "sync_status"),
    )
