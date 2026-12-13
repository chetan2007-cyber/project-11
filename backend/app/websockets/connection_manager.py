import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections per channel (e.g. `meeting:<id>`, `user:<id>`) with optional Redis Pub/Sub."""

    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._channels[channel].add(websocket)

    async def disconnect(self, channel: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._channels[channel].discard(websocket)
            if not self._channels[channel]:
                self._channels.pop(channel, None)

    async def broadcast(self, channel: str, event: dict[str, Any]) -> None:
        payload = json.dumps(event, default=str)
        async with self._lock:
            targets = list(self._channels.get(channel, set()))

        stale: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(payload)
            except Exception:
                stale.append(ws)

        if stale:
            async with self._lock:
                for ws in stale:
                    self._channels[channel].discard(ws)

    async def publish_redis_event(self, redis_url: str, channel: str, event: dict[str, Any]) -> None:
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(redis_url, socket_connect_timeout=1)
            await client.publish(f"hp:ws:{channel}", json.dumps(event, default=str))
            await client.aclose()
        except Exception:
            # Fallback to local in-memory broadcast if Redis is unavailable
            await self.broadcast(channel, event)


ws_manager = ConnectionManager()
