from typing import Any

import httpx

from app.core.exceptions import ProviderUnavailableError


class GoogleMeetClient:
    """
    Google Meet REST API v2 adapter.
    Note: Standard Google Calendar OAuth does NOT provide live meeting audio streams.
    Meet REST API v2 provides space metadata, conference records, and post-meeting
    transcripts/recordings only when Workspace recording/transcription is enabled and authorized.
    """

    BASE_URL = "https://meet.googleapis.com/v2"

    def __init__(self, access_token: str) -> None:
        self.headers = {"Authorization": f"Bearer {access_token}"}

    async def get_space(self, space_name: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{self.BASE_URL}/spaces/{space_name}", headers=self.headers)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Google Meet space lookup failed.", code="GOOGLE_MEET_ERROR")
            return resp.json()

    async def list_transcripts(self, conference_record_id: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                f"{self.BASE_URL}/conferenceRecords/{conference_record_id}/transcripts",
                headers=self.headers,
            )
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Google Meet transcript lookup failed.", code="GOOGLE_MEET_ERROR")
            return resp.json().get("transcripts", [])
