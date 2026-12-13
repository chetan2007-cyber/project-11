import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.core.constants import MeetingSource, MeetingType


class MeetingScheduleRequest(BaseModel):
    prompt: Optional[str] = Field(default=None, description="Natural-language scheduling request")
    team_id: Optional[uuid.UUID] = None
    title: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    duration_minutes: int = Field(default=30, ge=10, le=480)
    timezone: str = "Asia/Kolkata"
    meeting_type: MeetingType = MeetingType.ONLINE
    preferred_provider: Optional[MeetingSource] = None
    location: Optional[str] = None
    participant_ids: list[uuid.UUID] = Field(default_factory=list)
    include_entire_team: bool = False
    auto_select_alternative: bool = False
    sync_external: bool = True
    confirm: bool = True


class MeetingRescheduleRequest(BaseModel):
    new_start_time: datetime
    duration_minutes: int = Field(default=30, ge=10, le=480)
    reason: Optional[str] = None


class MeetingCancelRequest(BaseModel):
    reason: Optional[str] = None


class CalendarSyncRecordResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    user_id: uuid.UUID
    provider: str
    sync_status: str
    external_event_id: Optional[str]
    conference_link: Optional[str]
    error_message: Optional[str]
    attempts: int
    last_attempt_at: Optional[datetime]

    model_config = {"from_attributes": True}
