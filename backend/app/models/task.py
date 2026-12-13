import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ReviewStatus, TaskPriority, TaskStatus, TaskType
from app.core.database import Base, GUID, JSONType
from app.utils.datetime_utils import utc_now


class Task(Base):
    """Unified Task and Planner entity powering task lists, daily/weekly planner, deadlines, and dependencies."""

    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    team_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    primary_assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), default=TaskStatus.PENDING_REVIEW.value, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default=TaskPriority.MEDIUM.value, nullable=False)
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="Estimated duration in minutes")
    scheduled_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    task_type: Mapped[str] = mapped_column(String(32), default=TaskType.ACTION_ITEM.value, nullable=False)
    extraction_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default=ReviewStatus.PENDING.value, nullable=False)
    source_segment_ids: Mapped[Optional[list]] = mapped_column(JSONType, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    assignments = relationship("TaskAssignment", back_populates="task", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_tasks_team_status", "team_id", "status"),
        Index("ix_tasks_assignee_status", "primary_assignee_id", "status"),
        Index("ix_tasks_meeting_review", "meeting_id", "review_status"),
        Index("ix_tasks_scheduled_start", "scheduled_start"),
        Index("ix_tasks_deadline", "deadline"),
    )
