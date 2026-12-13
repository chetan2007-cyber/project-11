import asyncio
import base64
import json
import httpx
import websockets


async def main() -> None:
    base = "http://127.0.0.1:8000"
    async with httpx.AsyncClient(base_url=base, timeout=15) as c:
        h = await c.get("/api/v1/health")
        r = await c.get("/api/v1/ready")
        d = await c.get("/docs")
        assert h.status_code == 200 and r.status_code == 200 and d.status_code == 200
        print("HEALTH_READY_DOCS_OK", h.json()["data"]["status"], r.json()["data"]["database"])

        reg = await c.post(
            "/api/v1/auth/register",
            json={"full_name": "WS Tester", "email": "wstest@example.com", "password": "Password123!"},
        )
        if reg.status_code == 409:
            reg = await c.post(
                "/api/v1/auth/login",
                json={"email": "wstest@example.com", "password": "Password123!"},
            )
        tok = reg.json()["data"]["tokens"]["access_token"]
        hdr = {"Authorization": f"Bearer {tok}"}

        team = (await c.post("/api/v1/teams", headers=hdr, json={"name": "WS Team"})).json()["data"]["id"]
        mtg = (
            await c.post("/api/v1/meetings", headers=hdr, json={"team_id": team, "title": "WS Mtg"})
        ).json()["data"]["id"]
        await c.post(f"/api/v1/meetings/{mtg}/consent", headers=hdr, json={"consent_status": "GRANTED"})
        rsess = (
            await c.post("/api/v1/recording-sessions", headers=hdr, json={"meeting_id": mtg})
        ).json()["data"]["id"]

        t = (
            await c.post("/api/v1/tasks", headers=hdr, json={"team_id": team, "title": "Lock Task"})
        ).json()["data"]
        tid = t["id"]
        u1 = await c.patch(f"/api/v1/tasks/{tid}", headers=hdr, json={"title": "Lock v2", "version": 1})
        assert u1.status_code == 200
        u_stale = await c.patch(f"/api/v1/tasks/{tid}", headers=hdr, json={"title": "Stale", "version": 1})
        assert u_stale.status_code == 409
        print("OPTIMISTIC_LOCK_OK")

    async with websockets.connect(f"ws://127.0.0.1:8000/ws/notifications?token={tok}") as ws:
        msg = json.loads(await ws.recv())
        assert msg["event"] == "NOTIFICATIONS_SUBSCRIBED"
        await ws.send(json.dumps({"type": "ping"}))
        assert json.loads(await ws.recv())["event"] == "PONG"
        print("WS_NOTIFICATIONS_OK")

    async with websockets.connect(f"ws://127.0.0.1:8000/ws/voice?token={tok}") as ws:
        assert json.loads(await ws.recv())["event"] == "VOICE_SESSION_READY"
        await ws.send(json.dumps({"type": "wake_word"}))
        assert json.loads(await ws.recv())["event"] == "LISTENING"
        await ws.send(json.dumps({"type": "command_text", "text": "Hey Pilot, what are my tasks today?"}))
        res = json.loads(await ws.recv())
        assert res["event"] == "COMMAND_RESULT"
        print("WS_VOICE_OK")

    async with websockets.connect(f"ws://127.0.0.1:8000/ws/recording-sessions/{rsess}/audio?token={tok}") as ws:
        assert json.loads(await ws.recv())["event"] == "RECORDING_STREAM_READY"
        b64 = base64.b64encode(b"RIFF....WAVEfmt ").decode()
        await ws.send(json.dumps({"type": "audio_chunk", "chunk_index": 0, "channel": "mic", "data_base64": b64}))
        ack = json.loads(await ws.recv())
        assert ack["event"] == "CHUNK_ACK"
        print("WS_RECORDING_OK")

    try:
        async with websockets.connect("ws://127.0.0.1:8000/ws/notifications") as ws:
            await ws.recv()
        raise AssertionError("Unauthenticated WS should have closed!")
    except Exception:
        print("WS_UNAUTH_REJECTED_OK")


if __name__ == "__main__":
    asyncio.run(main())
