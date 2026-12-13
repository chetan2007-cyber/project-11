import uuid
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field

from app.core.constants import LanguageCode


class VoiceCommandRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: Optional[LanguageCode] = None
    session_id: Optional[uuid.UUID] = None
    meeting_id: Optional[uuid.UUID] = None
    confirmed: bool = False


class VoiceExecuteRequest(BaseModel):
    intent: str
    entities: dict[str, Any] = Field(default_factory=dict)
    language: LanguageCode = LanguageCode.EN
    confirmed: bool = True


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: LanguageCode = LanguageCode.EN


class VoiceSessionResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    language: str
    last_intent: Optional[str]
    last_transcript: Optional[str]
    last_response: Optional[str]
    started_at: datetime
    last_activity_at: datetime

    model_config = {"from_attributes": True}
