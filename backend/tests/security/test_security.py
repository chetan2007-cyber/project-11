import io
import pytest
from httpx import AsyncClient

from app.core.exceptions import AuthenticationError
from app.core.security import verify_oauth_state


async def _register(client: AsyncClient, name: str, email: str) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"full_name": name, "email": email, "password": "Password123!"},
    )
    assert resp.status_code == 201
    return resp.json()["data"]


@pytest.mark.asyncio
async def test_unauthorized_access_rejected(client: AsyncClient):
    resp = await client.get("/api/v1/tasks")
    assert resp.status_code == 401
    assert resp.json()["success"] is False


@pytest.mark.asyncio
async def test_cross_team_data_isolation(client: AsyncClient):
    user_a = await _register(client, "User A", "a@isolation.com")
    user_b = await _register(client, "User B", "b@isolation.com")
    ha = {"Authorization": f"Bearer {user_a['tokens']['access_token']}"}
    hb = {"Authorization": f"Bearer {user_b['tokens']['access_token']}"}

    team_a = (await client.post("/api/v1/teams", headers=ha, json={"name": "Private Team A"})).json()["data"]["id"]
    meeting_a = (
        await client.post("/api/v1/meetings", headers=ha, json={"team_id": team_a, "title": "Secret Meeting"})
    ).json()["data"]["id"]
    task_a = (
        await client.post("/api/v1/tasks", headers=ha, json={"team_id": team_a, "title": "Secret Task"})
    ).json()["data"]["id"]

    # User B knows the exact UUIDs, but must be blocked with 403 Forbidden
    assert (await client.get(f"/api/v1/meetings/{meeting_a}", headers=hb)).status_code == 403
    assert (await client.get(f"/api/v1/meetings/{meeting_a}/transcript", headers=hb)).status_code == 403
    assert (await client.get(f"/api/v1/tasks/{task_a}", headers=hb)).status_code == 403


@pytest.mark.asyncio
async def test_refresh_token_rotation_and_reuse_detection(client: AsyncClient):
    user = await _register(client, "Rotate User", "rotate@test.com")
    refresh_1 = user["tokens"]["refresh_token"]

    # First refresh succeeds
    r1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert r1.status_code == 200
    refresh_2 = r1.json()["data"]["tokens"]["refresh_token"]
    assert refresh_2 != refresh_1

    # Reusing refresh_1 must fail and revoke the token family
    reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert reuse.status_code == 401

    # Even refresh_2 is now revoked because family was compromised
    r2 = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2})
    assert r2.status_code == 401


@pytest.mark.asyncio
async def test_malicious_file_upload_rejected(client: AsyncClient):
    user = await _register(client, "Upload User", "upload@test.com")
    headers = {"Authorization": f"Bearer {user['tokens']['access_token']}"}
    team_id = (await client.post("/api/v1/teams", headers=headers, json={"name": "Upload Team"})).json()["data"]["id"]
    meeting_id = (
        await client.post("/api/v1/meetings", headers=headers, json={"team_id": team_id, "title": "Upload Test"})
    ).json()["data"]["id"]
    await client.post(
        f"/api/v1/meetings/{meeting_id}/consent",
        headers=headers,
        json={"consent_status": "GRANTED"},
    )

    malicious = io.BytesIO(b"#!/bin/bash\nrm -rf /")
    resp = await client.post(
        f"/api/v1/meetings/{meeting_id}/audio",
        headers=headers,
        files={"file": ("exploit.sh", malicious, "application/x-sh")},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "UNSUPPORTED_AUDIO_FORMAT"


def test_oauth_state_validation_rejects_tampering():
    with pytest.raises(AuthenticationError):
        verify_oauth_state("tampered.jwt.token", "GOOGLE")
