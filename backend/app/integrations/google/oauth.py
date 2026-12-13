from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError

GOOGLE_SCOPES = [
    "openid",
    "email",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/calendar.events",
    # Google Meet REST API v2 metadata & transcript/recording retrieval (requires Workspace admin approval for sensitive scopes)
    "https://www.googleapis.com/auth/meetings.space.readonly",
]


def build_google_auth_url(state: str) -> str:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID:
        raise ProviderUnavailableError("GOOGLE_CLIENT_ID is not configured.", code="GOOGLE_NOT_CONFIGURED")
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


async def exchange_google_code(code: str) -> dict:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise ProviderUnavailableError("Google OAuth credentials are not configured.", code="GOOGLE_NOT_CONFIGURED")

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code >= 400:
            raise ProviderUnavailableError("Failed to exchange Google OAuth code.", code="GOOGLE_OAUTH_ERROR")
        data = resp.json()

    expires_in = int(data.get("expires_in", 3600))
    data["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return data


async def refresh_google_token(refresh_token: str) -> dict:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "refresh_token": refresh_token,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code >= 400:
            raise ProviderUnavailableError("Failed to refresh Google OAuth token.", code="GOOGLE_REFRESH_ERROR")
        data = resp.json()
    expires_in = int(data.get("expires_in", 3600))
    data["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return data
