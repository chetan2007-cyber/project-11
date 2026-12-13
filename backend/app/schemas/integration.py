import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class IntegrationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    provider: str
    scopes: list[str]
    connection_status: str
    external_account_email: Optional[str]
    token_expiry: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OAuthConnectResponse(BaseModel):
    provider: str
    authorization_url: str
    state: str
