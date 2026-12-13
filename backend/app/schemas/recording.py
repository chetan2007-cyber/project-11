import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RecordingSessionCreateRequest(BaseModel):
    meeting_id: uuid.UUID
    source_type: str = Field(default="DESKTOP_COMPANION", pattern="^(DESKTOP_COMPANION|BROWSER|UPLOAD)$")
    channels_mode: str = Field(default="DUAL_MIC_SYSTEM", pattern="^(SINGLE|DUAL_MIC_SYSTEM)$")
    audio_format: str = Field(default="wav", pattern="^(wav|mp3|aac|m4a|webm)$")
    sample_rate: int = Field(default=16000, ge=8000, le=96000)


class RecordingSessionResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    user_id: uuid.UUID
    status: str
    source_type: str
    channels_mode: str
    audio_format: str
    sample_rate: int
    total_chunks: int
    total_bytes: int
    storage_url: Optional[str]
    started_at: Optional[datetime]
    paused_at: Optional[datetime]
    ended_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class RecordingChunkResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    chunk_index: int
    channel: str
    size_bytes: int
    checksum_sha256: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
