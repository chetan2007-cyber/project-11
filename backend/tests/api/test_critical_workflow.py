import io
import pytest
from httpx import AsyncClient


async def _register(client: AsyncClient, name: str, email: str, lang: str = "en") -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123!",
            "preferred_language": lang,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


@pytest.mark.asyncio
async def test_complete_end_to_end_meeting_to_planner_and_voice_workflow(client: AsyncClient):
    # 1. Create a team with 10 employees (1 lead + 9 employees)
    lead_data = await _register(client, "Rahul Lead", "rahul@team.com")
    lead_headers = {"Authorization": f"Bearer {lead_data['tokens']['access_token']}"}

    team_resp = await client.post(
        "/api/v1/teams",
        headers=lead_headers,
        json={"name": "Engineering Squad", "organization_name": "HuddlePilot"},
    )
    assert team_resp.status_code == 201
    team_id = team_resp.json()["data"]["id"]

    employees = []
    for i in range(1, 10):
        emp = await _register(client, f"Employee {i}", f"emp{i}@team.com", lang="kn" if i == 2 else "en")
        employees.append(emp)
        add_resp = await client.post(
            f"/api/v1/teams/{team_id}/members",
            headers=lead_headers,
            json={"user_id": emp["user"]["id"], "role": "EMPLOYEE"},
        )
        assert add_resp.status_code == 201

    members_resp = await client.get(f"/api/v1/teams/{team_id}/members", headers=lead_headers)
    assert len(members_resp.json()["data"]) == 10

    priya = employees[0]
    priya_headers = {"Authorization": f"Bearer {priya['tokens']['access_token']}"}
    arjun = employees[1]

    # 2. Create a meeting
    meeting_resp = await client.post(
        "/api/v1/meetings",
        headers=lead_headers,
        json={
            "team_id": team_id,
            "title": "Release Sprint Planning",
            "meeting_type": "OFFLINE",
            "source": "MANUAL_UPLOAD",
            "language": "kn-en",
            "participants": [
                {"user_id": priya["user"]["id"], "display_name": "Priya", "is_presenter": False},
                {"user_id": arjun["user"]["id"], "display_name": "Arjun", "is_presenter": False},
            ],
        },
    )
    assert meeting_resp.status_code == 201
    meeting_id = meeting_resp.json()["data"]["id"]

    # Verify audio upload is blocked before consent
    fake_wav = io.BytesIO(b"RIFF....WAVEfmt ")
    no_consent_upload = await client.post(
        f"/api/v1/meetings/{meeting_id}/audio",
        headers=lead_headers,
        files={"file": ("meeting.wav", fake_wav, "audio/wav")},
    )
    assert no_consent_upload.status_code == 400
    assert no_consent_upload.json()["error"]["code"] == "CONSENT_REQUIRED"

    # 3. Record participant consent
    consent_resp = await client.post(
        f"/api/v1/meetings/{meeting_id}/consent",
        headers=lead_headers,
        json={"consent_status": "GRANTED", "consent_method": "IN_APP"},
    )
    assert consent_resp.status_code == 200

    # 4. Upload a meeting recording (with process_sync=true for test execution)
    fake_wav = io.BytesIO(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00")
    upload_resp = await client.post(
        f"/api/v1/meetings/{meeting_id}/audio?process_sync=true",
        headers=lead_headers,
        files={"file": ("sprint.wav", fake_wav, "audio/wav")},
    )
    assert upload_resp.status_code == 202
    assert upload_resp.json()["data"]["processing_status"] == "REVIEW_REQUIRED"

    # 5 & 6. Verify transcript & speaker labels
    transcript_resp = await client.get(f"/api/v1/meetings/{meeting_id}/transcript", headers=lead_headers)
    assert transcript_resp.status_code == 200
    segments = transcript_resp.json()["data"]["segments"]
    assert len(segments) == 3
    assert segments[0]["speaker_id"] == "speaker_1"
    assert segments[1]["language"] == "kn-en"

    # 7. Verify meeting summary
    summary_resp = await client.get(f"/api/v1/meetings/{meeting_id}/summary", headers=lead_headers)
    assert summary_resp.status_code == 200
    assert summary_resp.json()["data"]["summary"]

    # 8 & 9. Verify 3 tasks extracted and stored as PENDING_REVIEW
    review_resp = await client.get(f"/api/v1/meetings/{meeting_id}/tasks/review", headers=lead_headers)
    assert review_resp.status_code == 200
    draft_tasks = review_resp.json()["data"]
    assert len(draft_tasks) == 3
    assert all(t["status"] == "PENDING_REVIEW" and t["review_status"] == "PENDING" for t in draft_tasks)

    t1_id, t2_id, t3_id = draft_tasks[0]["id"], draft_tasks[1]["id"], draft_tasks[2]["id"]

    # Assign Task 1 -> Rahul, Task 2 -> Priya, Task 3 -> Arjun
    await client.patch(
        f"/api/v1/meetings/{meeting_id}/tasks/{t1_id}/review",
        headers=lead_headers,
        json={"primary_assignee_id": lead_data["user"]["id"]},
    )
    await client.patch(
        f"/api/v1/meetings/{meeting_id}/tasks/{t2_id}/review",
        headers=lead_headers,
        json={"primary_assignee_id": priya["user"]["id"]},
    )
    await client.patch(
        f"/api/v1/meetings/{meeting_id}/tasks/{t3_id}/review",
        headers=lead_headers,
        json={"primary_assignee_id": arjun["user"]["id"]},
    )

    # 10 & 11. Confirm tasks (Task 1 -> ASSIGNED, Task 2 -> BLOCKED on Task 1, Task 3 -> BLOCKED on Task 2)
    confirm_resp = await client.post(
        f"/api/v1/meetings/{meeting_id}/tasks/confirm",
        headers=lead_headers,
        json={"task_ids": [t1_id, t2_id, t3_id]},
    )
    assert confirm_resp.status_code == 200
    confirmed = confirm_resp.json()["data"]
    assert confirmed[0]["status"] == "ASSIGNED"
    assert confirmed[1]["status"] == "BLOCKED"
    assert confirmed[2]["status"] == "BLOCKED"

    # 12. Verify tasks appear in daily planners
    lead_daily = await client.get("/api/v1/planner/daily", headers=lead_headers)
    assert lead_daily.status_code == 200
    assert any(t["id"] == t1_id for t in lead_daily.json()["data"]["todays_tasks"])

    priya_daily = await client.get("/api/v1/planner/daily", headers=priya_headers)
    assert any(t["id"] == t2_id for t in priya_daily.json()["data"]["blocked_tasks"])

    # 13 & 14. Complete Task 1 -> automatically unlocks Task 2
    comp_resp = await client.post(f"/api/v1/tasks/{t1_id}/complete", headers=lead_headers)
    assert comp_resp.status_code == 200
    comp_data = comp_resp.json()["data"]
    assert comp_data["fully_completed"] is True
    assert len(comp_data["unlocked_tasks"]) == 1
    assert comp_data["unlocked_tasks"][0]["id"] == t2_id
    assert comp_data["unlocked_tasks"][0]["status"] == "ASSIGNED"

    # 15. Verify Priya received unlock notification
    priya_notifs = await client.get("/api/v1/notifications", headers=priya_headers)
    assert priya_notifs.status_code == 200
    assert any(n["notification_type"] == "DEPENDENCY_UNLOCKED" for n in priya_notifs.json()["data"]["items"])

    # 16. Verify weekly planner reflects updated state
    lead_weekly = await client.get("/api/v1/planner/weekly", headers=lead_headers)
    assert lead_weekly.status_code == 200
    t1_weekly = next(t for t in lead_weekly.json()["data"]["all_assigned_tasks"] if t["id"] == t1_id)
    assert t1_weekly["status"] == "COMPLETED"

    # Test Presenter Brief
    brief_resp = await client.get(f"/api/v1/meetings/{meeting_id}/presenter-brief", headers=lead_headers)
    assert brief_resp.status_code == 200
    assert "agenda" in brief_resp.json()["data"]["brief"]

    # Test Hey Pilot bilingual voice command (Kannada)
    voice_kn = await client.post(
        "/api/v1/voice/command",
        headers=priya_headers,
        json={"text": "Hey Pilot, ಇವತ್ತು ನನಗೆ ಯಾವ ಕೆಲಸಗಳಿವೆ?"},
    )
    assert voice_kn.status_code == 200
    assert voice_kn.json()["data"]["intent"] == "QUERY_SCHEDULE"
    assert voice_kn.json()["data"]["language"] == "kn"

    # Regression: voice schedule query after user has a completed task (tests completed_at tz comparison)
    voice_en_after_complete = await client.post(
        "/api/v1/voice/command",
        headers=lead_headers,
        json={"text": "Hey Pilot, what are my tasks today?"},
    )
    assert voice_en_after_complete.status_code == 200
    assert voice_en_after_complete.json()["data"]["intent"] == "QUERY_SCHEDULE"


@pytest.mark.asyncio
async def test_collaborative_task_completion(client: AsyncClient):
    u1 = await _register(client, "Collab One", "c1@test.com")
    u2 = await _register(client, "Collab Two", "c2@test.com")
    h1 = {"Authorization": f"Bearer {u1['tokens']['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['tokens']['access_token']}"}

    team_resp = await client.post("/api/v1/teams", headers=h1, json={"name": "Collab Team"})
    team_id = team_resp.json()["data"]["id"]
    await client.post(f"/api/v1/teams/{team_id}/members", headers=h1, json={"user_id": u2["user"]["id"]})

    task_resp = await client.post(
        "/api/v1/tasks",
        headers=h1,
        json={
            "team_id": team_id,
            "title": "Joint Final Review",
            "primary_assignee_id": u1["user"]["id"],
            "collaborator_ids": [u2["user"]["id"]],
        },
    )
    task_id = task_resp.json()["data"]["id"]

    # First collaborator completes -> still IN_PROGRESS
    r1 = await client.post(f"/api/v1/tasks/{task_id}/complete", headers=h1)
    assert r1.status_code == 200
    assert r1.json()["data"]["fully_completed"] is False
    assert r1.json()["data"]["task"]["status"] == "IN_PROGRESS"

    # Second collaborator completes -> now COMPLETED
    r2 = await client.post(f"/api/v1/tasks/{task_id}/complete", headers=h2)
    assert r2.status_code == 200
    assert r2.json()["data"]["fully_completed"] is True
    assert r2.json()["data"]["task"]["status"] == "COMPLETED"
