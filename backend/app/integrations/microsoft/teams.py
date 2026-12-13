from typing import Any

import httpx

from app.core.exceptions import ProviderUnavailableError


class MicrosoftTeamsClient:
    """
    Microsoft Graph Teams OnlineMeeting adapter.
    Note: Live real-time audio capture requires a registered Teams Calling/Media Bot
    with Graph Communications API & tenant admin consent. Standard Graph permissions
    only provide meeting metadata and post-meeting transcripts/recordings when enabled.
    """

    BASE_URL = "https://graph.microsoft.com/v1.0"

    def __init__(self, access_token: str) -> None:
        self.headers = {"Authorization": f"Bearer {access_token}"}

    async def get_online_meeting(self, meeting_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{self.BASE_URL}/me/onlineMeetings/{meeting_id}", headers=self.headers)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Teams meeting lookup failed.", code="TEAMS_API_ERROR")
            return resp.json()

    async def list_transcripts(self, meeting_id: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                f"{self.BASE_URL}/me/onlineMeetings/{meeting_id}/transcripts",
                headers=self.headers,
            )
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Teams transcript lookup failed.", code="TEAMS_API_ERROR")
            return resp.json().get("value", [])
