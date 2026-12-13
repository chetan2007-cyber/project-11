import uuid
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import AttendanceStatus
from app.core.database import Base, GUID


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    meeting_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    speaker_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_presenter: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attendance_status: Mapped[str] = mapped_column(String(32), default=AttendanceStatus.INVITED.value, nullable=False)

    meeting = relationship("Meeting", back_populates="participants")

    __table_args__ = (
        Index("ix_meeting_participants_meeting_user", "meeting_id", "user_id"),
    )
