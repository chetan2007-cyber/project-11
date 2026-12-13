from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_ws_user
from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.websockets.connection_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/notifications")
async def notifications_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        user = await get_ws_user(websocket, db, token=token)
    except AuthenticationError:
        await websocket.close(code=1008)
        return

    channel = f"notifications:{user.id}"
    await ws_manager.connect(channel, websocket)
    await websocket.send_json({"event": "NOTIFICATIONS_SUBSCRIBED", "user_id": str(user.id)})

    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({"event": "PONG"})
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)
