import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ReminderCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    message: str = Field(min_length=2, max_length=1000)
    remind_at: datetime
    task_id: Optional[uuid.UUID] = None
    meeting_id: Optional[uuid.UUID] = None


class ReminderResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    task_id: Optional[uuid.UUID]
    meeting_id: Optional[uuid.UUID]
    reminder_type: str
    title: str
    message: str
    remind_at: datetime
    is_sent: bool
    sent_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}
