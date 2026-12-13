import uuid
from datetime import datetime, time, timezone

import pytest

from app.ai.validators.structured_output import (
    ExtractedDraftTask,
    MeetingIntelligenceOutput,
    parse_and_validate_json,
    sanitize_extracted_assignees,
)
from app.core.constants import DependencyType, TaskPriority, TaskStatus, UserRole
from app.core.exceptions import BadRequestError, ConflictError
from app.models.task import Task
from app.models.team import Team
from app.models.user import User
from app.services.dependency_service import DependencyService
from app.speech.language_detection import detect_segment_language
from app.utils.datetime_utils import combine_local_to_utc


def test_language_detection_english_kannada_codemixed():
    assert detect_segment_language("We will deploy the API on Friday.") == "en"
    assert detect_segment_language("ನಾವು ನಾಳೆ ಮೀಟಿಂಗ್ ಮಾಡೋಣ.") == "kn"
    assert detect_segment_language("ನಾವು testing ನಾಳೆ complete ಮಾಡಬೇಕು.") == "kn-en"


def test_structured_output_sanitizes_hallucinated_assignees():
    valid_id = uuid.uuid4()
    fake_id = uuid.uuid4()
    output = MeetingIntelligenceOutput(
        meeting_summary="Test summary",
        draft_tasks=[
            ExtractedDraftTask(title="Valid Task", assignee_id=str(valid_id), priority=TaskPriority.HIGH),
            ExtractedDraftTask(title="Hallucinated Task", assignee_id=str(fake_id), priority=TaskPriority.LOW),
        ],
    )
    cleaned = sanitize_extracted_assignees(output, {valid_id})
    assert cleaned.draft_tasks[0].assignee_id == str(valid_id)
    assert cleaned.draft_tasks[1].assignee_id is None


def test_parse_and_validate_json_strips_markdown_fences():
    raw = '```json\n{"meeting_summary": "Done", "draft_tasks": []}\n```'
    parsed = parse_and_validate_json(raw, MeetingIntelligenceOutput)
    assert parsed.meeting_summary == "Done"


@pytest.mark.asyncio
async def test_dependency_dag_prevents_cycles(db_session):
    user = User(full_name="Tester", email="dag@test.com", password_hash="hash")
    db_session.add(user)
    await db_session.flush()

    team = Team(name="DAG Team", created_by=user.id)
    db_session.add(team)
    await db_session.flush()

    t1 = Task(team_id=team.id, title="T1", created_by=user.id, status=TaskStatus.ASSIGNED.value)
    t2 = Task(team_id=team.id, title="T2", created_by=user.id, status=TaskStatus.ASSIGNED.value)
    t3 = Task(team_id=team.id, title="T3", created_by=user.id, status=TaskStatus.ASSIGNED.value)
    db_session.add_all([t1, t2, t3])
    await db_session.flush()

    svc = DependencyService(db_session)

    # Self-loop rejected
    with pytest.raises(BadRequestError):
        await svc.add_dependency(t1.id, t1.id)

    # T1 -> T2 -> T3
    await svc.add_dependency(t1.id, t2.id, DependencyType.FINISH_TO_START)
    await svc.add_dependency(t2.id, t3.id, DependencyType.FINISH_TO_START)

    assert t2.status == TaskStatus.BLOCKED.value
    assert t3.status == TaskStatus.BLOCKED.value

    # T3 -> T1 creates cycle -> rejected
    with pytest.raises(ConflictError):
        await svc.add_dependency(t3.id, t1.id, DependencyType.FINISH_TO_START)


def test_timezone_conversion():
    from datetime import date
    utc_dt = combine_local_to_utc(date(2026, 12, 14), time(9, 30), "Asia/Kolkata")
    assert utc_dt.hour == 4
    assert utc_dt.minute == 0
