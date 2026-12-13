import base64
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_ws_user
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.services.recording_service import RecordingService
from app.websockets.connection_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/recording-sessions/{session_id}/audio")
async def recording_audio_websocket(
    websocket: WebSocket,
    session_id: uuid.UUID,
    token: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> None:
    svc = RecordingService(db)
    try:
        user = await get_ws_user(websocket, db, token=token)
        session = await svc.get_session_authorized(session_id, user.id)
    except (AuthenticationError, AuthorizationError, NotFoundError):
        await websocket.close(code=1008)
        return

    channel = f"recording:{session_id}"
    await ws_manager.connect(channel, websocket)
    await websocket.send_json(
        {
            "event": "RECORDING_STREAM_READY",
            "session_id": str(session.id),
            "meeting_id": str(session.meeting_id),
            "status": session.status,
        }
    )

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "ping")
            if msg_type == "ping":
                await websocket.send_json({"event": "PONG"})
            elif msg_type == "audio_chunk":
                try:
                    raw_b64 = data.get("data_base64", "")
                    chunk_bytes = base64.b64decode(raw_b64)
                    chunk = await svc.ingest_chunk(
                        session_id=session.id,
                        user=user,
                        chunk_index=int(data.get("chunk_index", 0)),
                        channel=data.get("channel", "mixed"),
                        data=chunk_bytes,
                        expected_sha256=data.get("checksum_sha256"),
                        duration_ms=data.get("duration_ms"),
                    )
                    await db.commit()
                    await websocket.send_json(
                        {
                            "event": "CHUNK_ACK",
                            "chunk_index": chunk.chunk_index,
                            "channel": chunk.channel,
                            "size_bytes": chunk.size_bytes,
                        }
                    )
                except (BadRequestError, ConflictError) as exc:
                    await websocket.send_json({"event": "CHUNK_ERROR", "code": exc.code, "message": exc.message})
            elif msg_type == "pause":
                await svc.pause_session(session.id, user)
                await db.commit()
                await websocket.send_json({"event": "SESSION_PAUSED"})
            elif msg_type == "resume":
                await svc.resume_session(session.id, user)
                await db.commit()
                await websocket.send_json({"event": "SESSION_RESUMED"})
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)
