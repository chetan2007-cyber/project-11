import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import LanguageCode, MeetingSource, MeetingType, ProcessingStatus
from app.core.database import Base, GUID, JSONType
from app.utils.datetime_utils import utc_now


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    team_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    meeting_type: Mapped[str] = mapped_column(String(32), default=MeetingType.OFFLINE.value, nullable=False)
    source: Mapped[str] = mapped_column(String(32), default=MeetingSource.MANUAL_UPLOAD.value, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    recording_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), default=ProcessingStatus.CREATED.value, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    analysis_metadata: Mapped[Optional[dict]] = mapped_column(JSONType, nullable=True)
    language: Mapped[str] = mapped_column(String(16), default=LanguageCode.EN.value, nullable=False)
    external_meeting_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    participants = relationship("MeetingParticipant", back_populates="meeting", cascade="all, delete-orphan")
    consents = relationship("MeetingConsent", back_populates="meeting", cascade="all, delete-orphan")
    transcript_segments = relationship("TranscriptSegment", back_populates="meeting", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_meetings_team_status", "team_id", "processing_status"),
        Index("ix_meetings_team_created", "team_id", "created_at"),
    )
