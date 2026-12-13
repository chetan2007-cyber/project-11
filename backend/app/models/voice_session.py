import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import LanguageCode
from app.core.database import Base, GUID, JSONType
from app.utils.datetime_utils import utc_now


class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default=LanguageCode.EN.value, nullable=False)
    last_intent: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_transcript: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    last_response: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    context_data: Mapped[Optional[dict]] = mapped_column(JSONType, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_voice_sessions_user_started", "user_id", "started_at"),
    )
