import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class NotificationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    team_id: Optional[uuid.UUID]
    notification_type: str
    title: str
    message: str
    language: str
    scheduled_at: Optional[datetime]
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    delivery_status: str
    metadata_json: Optional[dict]

    model_config = {"from_attributes": True}
