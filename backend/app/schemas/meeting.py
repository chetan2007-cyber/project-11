import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.core.constants import (
    ConsentMethod,
    ConsentStatus,
    LanguageCode,
    MeetingSource,
    MeetingType,
)


class ParticipantCreate(BaseModel):
    user_id: Optional[uuid.UUID] = None
    display_name: str = Field(min_length=1, max_length=150)
    is_presenter: bool = False


class MeetingCreateRequest(BaseModel):
    team_id: uuid.UUID
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    meeting_type: MeetingType = MeetingType.OFFLINE
    source: MeetingSource = MeetingSource.MANUAL_UPLOAD
    language: LanguageCode = LanguageCode.EN
    started_at: Optional[datetime] = None
    participants: list[ParticipantCreate] = Field(default_factory=list)


class ConsentRecordRequest(BaseModel):
    participant_id: Optional[uuid.UUID] = None
    consent_status: ConsentStatus
    consent_method: ConsentMethod = ConsentMethod.IN_APP


class MeetingParticipantResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    user_id: Optional[uuid.UUID]
    display_name: str
    speaker_id: Optional[str]
    is_presenter: bool
    attendance_status: str

    model_config = {"from_attributes": True}


class MeetingConsentResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    participant_id: uuid.UUID
    consent_status: str
    consent_method: str
    consented_at: Optional[datetime]
    withdrawn_at: Optional[datetime]

    model_config = {"from_attributes": True}


class MeetingResponse(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    title: str
    description: Optional[str]
    meeting_type: str
    source: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    recording_url: Optional[str]
    processing_status: str
    summary: Optional[str]
    analysis_metadata: Optional[dict]
    language: str
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class MeetingStatusResponse(BaseModel):
    meeting_id: uuid.UUID
    processing_status: str
    recording_url: Optional[str]
    segment_count: int = 0
    latest_job_status: Optional[str] = None
