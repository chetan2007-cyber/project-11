import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ConsentMethod, ConsentStatus
from app.core.database import Base, GUID


class MeetingConsent(Base):
    __tablename__ = "meeting_consents"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    participant_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("meeting_participants.id", ondelete="CASCADE"), nullable=False
    )
    consent_status: Mapped[str] = mapped_column(String(32), default=ConsentStatus.PENDING.value, nullable=False)
    consent_method: Mapped[str] = mapped_column(String(32), default=ConsentMethod.IN_APP.value, nullable=False)
    consented_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    meeting = relationship("Meeting", back_populates="consents")

    __table_args__ = (
        UniqueConstraint("meeting_id", "participant_id", name="uq_meeting_consent_participant"),
        Index("ix_meeting_consents_meeting_status", "meeting_id", "consent_status"),
    )
