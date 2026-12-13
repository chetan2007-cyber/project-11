import json
import uuid
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, ValidationError

from app.core.constants import TaskPriority, VoiceIntent


class ExtractedDecision(BaseModel):
    decision: str
    status: str = "FINALIZED"  # FINALIZED | PENDING
    source_segment_ids: list[str] = Field(default_factory=list)


class ExtractedFollowUpMeeting(BaseModel):
    title: str
    proposed_datetime: Optional[datetime] = None
    requires_confirmation: bool = True


class ExtractedDraftTask(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    assignee_id: Optional[str] = None
    collaborator_ids: list[str] = Field(default_factory=list)
    deadline: Optional[datetime] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    estimated_duration: Optional[int] = Field(default=60, ge=5, le=480)
    dependencies: list[str] = Field(default_factory=list, description="Titles or temp indices of prerequisite draft tasks")
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    source_segment_ids: list[str] = Field(default_factory=list)


class MeetingIntelligenceOutput(BaseModel):
    meeting_summary: str
    important_discussions: list[str] = Field(default_factory=list)
    key_decisions: list[ExtractedDecision] = Field(default_factory=list)
    follow_up_meetings: list[ExtractedFollowUpMeeting] = Field(default_factory=list)
    draft_tasks: list[ExtractedDraftTask] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)
    risks_and_blockers: list[str] = Field(default_factory=list)


class IntentClassificationOutput(BaseModel):
    intent: VoiceIntent = VoiceIntent.UNKNOWN
    language: str = "en"
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    entities: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
    clarification_question: Optional[str] = None


class PresenterBriefOutput(BaseModel):
    agenda: list[str] = Field(default_factory=list)
    talking_points: list[str] = Field(default_factory=list)
    relevant_decisions: list[str] = Field(default_factory=list)
    outstanding_tasks: list[dict[str, Any]] = Field(default_factory=list)
    previous_meeting_outcomes: list[str] = Field(default_factory=list)
    unresolved_blockers: list[str] = Field(default_factory=list)


def parse_and_validate_json(raw_text: str, model_cls: type[BaseModel]) -> BaseModel:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    try:
        data = json.loads(cleaned)
        return model_cls.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Structured AI output failed schema validation: {exc}") from exc


def sanitize_extracted_assignees(
    output: MeetingIntelligenceOutput,
    valid_member_ids: set[uuid.UUID],
) -> MeetingIntelligenceOutput:
    """Prevent hallucinated employee UUIDs by nullifying any assignee_id not in the team."""
    valid_str = {str(uid) for uid in valid_member_ids}
    for task in output.draft_tasks:
        if task.assignee_id and task.assignee_id not in valid_str:
            task.assignee_id = None
        task.collaborator_ids = [cid for cid in task.collaborator_ids if cid in valid_str]
    return output
