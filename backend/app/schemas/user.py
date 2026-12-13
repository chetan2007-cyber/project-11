import uuid
from datetime import datetime, time
from typing import Optional
from pydantic import BaseModel, Field

from app.core.constants import LanguageCode


class UserResponse(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    preferred_language: str
    timezone: str
    shift_start_time: time
    logoff_time: time
    working_days: list[int]
    notification_preferences: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[LanguageCode] = None
    timezone: Optional[str] = Field(default=None, max_length=64)
    shift_start_time: Optional[time] = None
    logoff_time: Optional[time] = None
    working_days: Optional[list[int]] = None
    notification_preferences: Optional[dict] = None
