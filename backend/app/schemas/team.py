import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.core.constants import UserRole


class TeamCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    organization_name: Optional[str] = Field(default=None, max_length=150)


class TeamUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    description: Optional[str] = None
    organization_name: Optional[str] = Field(default=None, max_length=150)


class TeamAddMemberRequest(BaseModel):
    user_id: uuid.UUID
    role: UserRole = UserRole.EMPLOYEE


class TeamUpdateMemberRoleRequest(BaseModel):
    role: UserRole


class TeamResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    organization_name: Optional[str]
    created_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamMemberResponse(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    joined_at: datetime
    is_active: bool
