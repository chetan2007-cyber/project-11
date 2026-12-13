import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_ws_user
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError, NotFoundError
from app.services.meeting_service import MeetingService
from app.websockets.connection_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/meetings/{meeting_id}")
async def meeting_websocket(
    websocket: WebSocket,
    meeting_id: uuid.UUID,
    token: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        user = await get_ws_user(websocket, db, token=token)
        await MeetingService(db).get_meeting_authorized(meeting_id, user.id)
    except (AuthenticationError, AuthorizationError, NotFoundError):
        await websocket.close(code=1008)
        return

    channel = f"meeting:{meeting_id}"
    await ws_manager.connect(channel, websocket)
    await websocket.send_json({"event": "CONNECTED", "meeting_id": str(meeting_id)})

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "ping")
            if msg_type == "ping":
                await websocket.send_json({"event": "PONG"})
            elif msg_type in ("recording_status", "transcript_chunk", "speaker_change"):
                await ws_manager.broadcast(channel, {"event": msg_type.upper(), "data": data.get("data", {})})
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)
