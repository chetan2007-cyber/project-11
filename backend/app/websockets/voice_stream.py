from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_ws_user
from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.services.voice_command_service import VoiceCommandService
from app.websockets.connection_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/voice")
async def voice_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        user = await get_ws_user(websocket, db, token=token)
    except AuthenticationError:
        await websocket.close(code=1008)
        return

    channel = f"voice:{user.id}"
    await ws_manager.connect(channel, websocket)
    await websocket.send_json({"event": "VOICE_SESSION_READY", "user_id": str(user.id)})

    service = VoiceCommandService(db)
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "ping")
            if msg_type == "ping":
                await websocket.send_json({"event": "PONG"})
            elif msg_type == "wake_word":
                await websocket.send_json({"event": "LISTENING", "wake_word": "Hey Pilot"})
            elif msg_type == "command_text":
                text = data.get("text", "")
                if text:
                    res = await service.process_text_command(
                        user=user,
                        text=text,
                        language_hint=data.get("language"),
                        confirmed=bool(data.get("confirmed", False)),
                    )
                    await db.commit()
                    await websocket.send_json({"event": "COMMAND_RESULT", "data": res})
            elif msg_type == "audio_chunk":
                await websocket.send_json({"event": "PARTIAL_TRANSCRIPT", "text": data.get("partial_text", "")})
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)
