import hashlib
import io
from datetime import datetime, timedelta, timezone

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
async def test_10_member_autonomous_scheduling_conflicts_reschedule_and_cancel(client: AsyncClient):
    lead = await _register(client, "Lead One", "lead1@sched.com")
    lead_h = {"Authorization": f"Bearer {lead['tokens']['access_token']}"}

    team_id = (
        await client.post("/api/v1/teams", headers=lead_h, json={"name": "Engineering"})
    ).json()["data"]["id"]

    members = []
    for i in range(1, 10):
        emp = await _register(client, f"Dev {i}", f"dev{i}@sched.com")
        members.append(emp)
        await client.post(
            f"/api/v1/teams/{team_id}/members",
            headers=lead_h,
            json={"user_id": emp["user"]["id"], "role": "EMPLOYEE"},
        )

    start_dt = (datetime.now(timezone.utc) + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)

    # 1. Schedule meeting for all 10 members via natural-language prompt
    sched_resp = await client.post(
        "/api/v1/meetings/schedule",
        headers=lead_h,
        json={
            "prompt": "Schedule a catch-up tomorrow at 3 PM for the 10-member engineering team",
            "team_id": team_id,
            "start_time": start_dt.isoformat(),
            "duration_minutes": 45,
            "include_entire_team": True,
            "sync_external": True,
            "confirm": True,
        },
    )
    assert sched_resp.status_code == 200, sched_resp.text
    sched_data = sched_resp.json()["data"]
    assert sched_data["status"] == "SCHEDULED"
    assert sched_data["participant_count"] == 10
    meeting_id = sched_data["meeting_id"]

    # 2. Verify every invitee sees the meeting in their daily planner & notifications
    dev1_h = {"Authorization": f"Bearer {members[0]['tokens']['access_token']}"}
    target_date = start_dt.astimezone(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    dev1_daily = await client.get(f"/api/v1/planner/daily?target_date={target_date}", headers=dev1_h)
    assert dev1_daily.status_code == 200
    assert any(m["id"] == meeting_id for m in dev1_daily.json()["data"]["upcoming_meetings"])

    # 3. Verify sync-status reports NOT_AUTHORIZED when external OAuth is not connected (never fakes SYNCED)
    sync_resp = await client.get(f"/api/v1/meetings/{meeting_id}/sync-status", headers=lead_h)
    assert sync_resp.status_code == 200
    sync_records = sync_resp.json()["data"]
    assert len(sync_records) == 10
    assert all(r["sync_status"] == "NOT_AUTHORIZED" for r in sync_records)

    # 4. Overlapping scheduling request must detect conflict and suggest alternatives
    conflict_resp = await client.post(
        "/api/v1/meetings/schedule",
        headers=lead_h,
        json={
            "title": "Overlapping Sync",
            "team_id": team_id,
            "start_time": start_dt.isoformat(),
            "duration_minutes": 30,
            "include_entire_team": True,
        },
    )
    assert conflict_resp.status_code == 200
    assert conflict_resp.json()["data"]["status"] == "CONFLICT"
    assert len(conflict_resp.json()["data"]["conflicts"]) >= 1
    assert len(conflict_resp.json()["data"]["alternatives"]) >= 1

    # 5. Voice command scheduling works via the same SchedulerService
    voice_sched = await client.post(
        "/api/v1/voice/command",
        headers=lead_h,
        json={"text": "Hey Pilot, schedule a meeting with the engineering team tomorrow at 5 PM"},
    )
    assert voice_sched.status_code == 200
    assert voice_sched.json()["data"]["intent"] == "SCHEDULE_MEETING"
    assert voice_sched.json()["data"]["status"] == "SCHEDULED"

    # 6. Reschedule and cancel
    new_start = start_dt + timedelta(hours=3)
    resched = await client.post(
        f"/api/v1/meetings/{meeting_id}/reschedule",
        headers=lead_h,
        json={"new_start_time": new_start.isoformat(), "duration_minutes": 45},
    )
    assert resched.status_code == 200

    cancel = await client.post(
        f"/api/v1/meetings/{meeting_id}/cancel",
        headers=lead_h,
        json={"reason": "Moved to async update"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["data"]["processing_status"] == "CANCELLED"


@pytest.mark.asyncio
async def test_bot_free_recording_session_chunked_resumable_and_consent_withdrawal(client: AsyncClient):
    user = await _register(client, "Host User", "host@rec.com")
    h = {"Authorization": f"Bearer {user['tokens']['access_token']}"}
    team_id = (await client.post("/api/v1/teams", headers=h, json={"name": "Rec Team"})).json()["data"]["id"]
    meeting_id = (
        await client.post("/api/v1/meetings", headers=h, json={"team_id": team_id, "title": "Companion Rec"})
    ).json()["data"]["id"]

    # Grant consent
    await client.post(f"/api/v1/meetings/{meeting_id}/consent", headers=h, json={"consent_status": "GRANTED"})

    # Create recording session
    sess_resp = await client.post(
        "/api/v1/recording-sessions",
        headers=h,
        json={"meeting_id": meeting_id, "source_type": "DESKTOP_COMPANION", "channels_mode": "DUAL_MIC_SYSTEM"},
    )
    assert sess_resp.status_code == 201
    session_id = sess_resp.json()["data"]["id"]

    # Upload chunk 0 (mic) with SHA-256 checksum
    chunk_bytes = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00"
    sha = hashlib.sha256(chunk_bytes).hexdigest()
    up0 = await client.post(
        f"/api/v1/recording-sessions/{session_id}/upload",
        headers=h,
        data={"chunk_index": "0", "channel": "mic", "checksum_sha256": sha, "duration_ms": "1000"},
        files={"file": ("chunk0.wav", io.BytesIO(chunk_bytes), "audio/wav")},
    )
    assert up0.status_code == 200

    # Idempotent retry of chunk 0 succeeds without duplicating
    up0_retry = await client.post(
        f"/api/v1/recording-sessions/{session_id}/upload",
        headers=h,
        data={"chunk_index": "0", "channel": "mic", "checksum_sha256": sha},
        files={"file": ("chunk0.wav", io.BytesIO(chunk_bytes), "audio/wav")},
    )
    assert up0_retry.status_code == 200

    # Pause & Resume
    assert (await client.post(f"/api/v1/recording-sessions/{session_id}/pause", headers=h)).status_code == 200
    assert (await client.post(f"/api/v1/recording-sessions/{session_id}/resume", headers=h)).status_code == 200

    # Complete & transcribe synchronously
    comp = await client.post(f"/api/v1/recording-sessions/{session_id}/complete?process_sync=true", headers=h)
    assert comp.status_code == 202
    assert comp.json()["data"]["meeting_processing_status"] == "REVIEW_REQUIRED"

    # Consent withdrawal blocks further chunk uploads on a new session
    sess2_id = (
        await client.post("/api/v1/recording-sessions", headers=h, json={"meeting_id": meeting_id})
    ).json()["data"]["id"]
    await client.post(f"/api/v1/meetings/{meeting_id}/consent", headers=h, json={"consent_status": "WITHDRAWN"})
    blocked_chunk = await client.post(
        f"/api/v1/recording-sessions/{sess2_id}/upload",
        headers=h,
        data={"chunk_index": "0", "channel": "mixed"},
        files={"file": ("chunk.wav", io.BytesIO(chunk_bytes), "audio/wav")},
    )
    assert blocked_chunk.status_code == 409
    assert blocked_chunk.json()["error"]["code"] == "CONSENT_WITHDRAWN"


@pytest.mark.asyncio
async def test_forgot_reset_password_and_team_management(client: AsyncClient):
    u1 = await _register(client, "Admin User", "admin@reset.com")
    h1 = {"Authorization": f"Bearer {u1['tokens']['access_token']}"}

    # Forgot & Reset password
    fp = await client.post("/api/v1/auth/forgot-password", json={"email": "admin@reset.com"})
    assert fp.status_code == 200
    reset_token = fp.json()["data"]["reset_token"]

    rp = await client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": reset_token, "new_password": "NewStrongPassword456!"},
    )
    assert rp.status_code == 200

    login_new = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@reset.com", "password": "NewStrongPassword456!"},
    )
    assert login_new.status_code == 200
    h1_new = {"Authorization": f"Bearer {login_new.json()['data']['tokens']['access_token']}"}

    # Team edit & member removal
    u2 = await _register(client, "Member Two", "m2@reset.com")
    team_id = (await client.post("/api/v1/teams", headers=h1_new, json={"name": "Alpha"})).json()["data"]["id"]
    await client.post(f"/api/v1/teams/{team_id}/members", headers=h1_new, json={"user_id": u2["user"]["id"]})
    upd = await client.patch(f"/api/v1/teams/{team_id}", headers=h1_new, json={"name": "Alpha Renamed"})
    assert upd.status_code == 200
    assert upd.json()["data"]["name"] == "Alpha Renamed"

    rem = await client.delete(f"/api/v1/teams/{team_id}/members/{u2['user']['id']}", headers=h1_new)
    assert rem.status_code == 200
