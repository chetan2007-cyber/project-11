from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError

MICROSOFT_SCOPES = [
    "offline_access",
    "User.Read",
    "Calendars.ReadWrite",
    # OnlineMeetings & Transcripts require organizational tenant admin consent
    "OnlineMeetings.Read",
    "OnlineMeetingTranscript.Read.All",
]


def build_microsoft_auth_url(state: str) -> str:
    settings = get_settings()
    if not settings.MICROSOFT_CLIENT_ID:
        raise ProviderUnavailableError("MICROSOFT_CLIENT_ID is not configured.", code="MICROSOFT_NOT_CONFIGURED")
    tenant = settings.MICROSOFT_TENANT_ID or "common"
    params = {
        "client_id": settings.MICROSOFT_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
        "response_mode": "query",
        "scope": " ".join(MICROSOFT_SCOPES),
        "state": state,
    }
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize?{urlencode(params)}"


async def exchange_microsoft_code(code: str) -> dict:
    settings = get_settings()
    if not settings.MICROSOFT_CLIENT_ID or not settings.MICROSOFT_CLIENT_SECRET:
        raise ProviderUnavailableError("Microsoft OAuth credentials are not configured.", code="MICROSOFT_NOT_CONFIGURED")
    tenant = settings.MICROSOFT_TENANT_ID or "common"
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "client_id": settings.MICROSOFT_CLIENT_ID,
                "client_secret": settings.MICROSOFT_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code >= 400:
            raise ProviderUnavailableError("Failed to exchange Microsoft OAuth code.", code="MICROSOFT_OAUTH_ERROR")
        data = resp.json()
    expires_in = int(data.get("expires_in", 3600))
    data["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return data


async def refresh_microsoft_token(refresh_token: str) -> dict:
    settings = get_settings()
    tenant = settings.MICROSOFT_TENANT_ID or "common"
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "client_id": settings.MICROSOFT_CLIENT_ID,
                "client_secret": settings.MICROSOFT_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )
        if resp.status_code >= 400:
            raise ProviderUnavailableError("Failed to refresh Microsoft OAuth token.", code="MICROSOFT_REFRESH_ERROR")
        data = resp.json()
    expires_in = int(data.get("expires_in", 3600))
    data["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return data
