import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.core.constants import DependencyType, TaskPriority, TaskStatus, TaskType


class TaskCreateRequest(BaseModel):
    team_id: uuid.UUID
    meeting_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    primary_assignee_id: Optional[uuid.UUID] = None
    collaborator_ids: list[uuid.UUID] = Field(default_factory=list)
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: Optional[datetime] = None
    estimated_duration: Optional[int] = Field(default=60, ge=5, le=480)
    task_type: TaskType = TaskType.ACTION_ITEM
    predecessor_task_ids: list[uuid.UUID] = Field(default_factory=list)


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = None
    primary_assignee_id: Optional[uuid.UUID] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    deadline: Optional[datetime] = None
    estimated_duration: Optional[int] = Field(default=None, ge=5, le=480)
    version: Optional[int] = None


class TaskReviewPatchRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = None
    primary_assignee_id: Optional[uuid.UUID] = None
    collaborator_ids: Optional[list[uuid.UUID]] = None
    deadline: Optional[datetime] = None
    priority: Optional[TaskPriority] = None
    estimated_duration: Optional[int] = Field(default=None, ge=5, le=480)
    predecessor_task_ids: Optional[list[uuid.UUID]] = None


class TaskConfirmRequest(BaseModel):
    task_ids: list[uuid.UUID] = Field(min_length=1)
    sync_to_calendar: bool = False


class TaskRejectRequest(BaseModel):
    task_ids: list[uuid.UUID] = Field(min_length=1)
    reason: Optional[str] = None


class TaskAssignmentResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    user_id: uuid.UUID
    assignment_role: str
    assignment_status: str
    assigned_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class TaskResponse(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    meeting_id: Optional[uuid.UUID]
    title: str
    description: Optional[str]
    created_by: uuid.UUID
    primary_assignee_id: Optional[uuid.UUID]
    status: str
    priority: str
    deadline: Optional[datetime]
    estimated_duration: Optional[int]
    scheduled_start: Optional[datetime]
    scheduled_end: Optional[datetime]
    task_type: str
    extraction_confidence: Optional[float]
    review_status: str
    version: int
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskDependencyResponse(BaseModel):
    id: uuid.UUID
    predecessor_task_id: uuid.UUID
    successor_task_id: uuid.UUID
    dependency_type: str
    created_at: datetime

    model_config = {"from_attributes": True}
