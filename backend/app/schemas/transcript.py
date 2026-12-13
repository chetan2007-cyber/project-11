import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class TranscriptSegmentResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    participant_id: Optional[uuid.UUID]
    speaker_id: str
    start_time: float
    end_time: float
    original_text: str
    normalized_text: Optional[str]
    language: str
    confidence: float
    created_at: datetime

    model_config = {"from_attributes": True}


class SpeakerCorrectionRequest(BaseModel):
    speaker_id: str
    participant_id: uuid.UUID
