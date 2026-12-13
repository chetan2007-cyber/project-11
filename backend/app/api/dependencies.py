import uuid
from typing import Optional

from fastapi import Depends, Header, Query, WebSocket
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user_repository import UserRepository

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise AuthenticationError("Missing authentication credentials.", code="MISSING_TOKEN")

    payload = decode_access_token(credentials.credentials)
    sub = payload.get("sub")
    if not sub:
        raise AuthenticationError("Invalid token subject.", code="INVALID_TOKEN")

    try:
        user_id = uuid.UUID(sub)
    except ValueError as exc:
        raise AuthenticationError("Invalid user identifier in token.", code="INVALID_TOKEN") from exc

    user = await UserRepository(db).get_by_id(user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User not found or inactive.", code="UNAUTHORIZED")
    return user


async def get_ws_user(
    websocket: WebSocket,
    db: AsyncSession,
    token: Optional[str] = None,
) -> User:
    """Authenticate WebSocket connections via query param `token` or Authorization header."""
    raw_token = token
    if not raw_token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            raw_token = auth_header[7:].strip()

    if not raw_token:
        raise AuthenticationError("WebSocket authentication token required.", code="WS_UNAUTHORIZED")

    payload = decode_access_token(raw_token)
    sub = payload.get("sub")
    if not sub:
        raise AuthenticationError("Invalid WebSocket token.", code="WS_UNAUTHORIZED")

    user = await UserRepository(db).get_by_id(uuid.UUID(sub))
    if not user or not user.is_active:
        raise AuthenticationError("WebSocket user inactive or not found.", code="WS_UNAUTHORIZED")
    return user


def get_idempotency_key(
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
) -> Optional[str]:
    return idempotency_key
