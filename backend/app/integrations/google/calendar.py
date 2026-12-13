from datetime import datetime
from typing import Any, Optional

import httpx

from app.core.exceptions import ProviderUnavailableError


class GoogleCalendarClient:
    BASE_URL = "https://www.googleapis.com/calendar/v3"

    def __init__(self, access_token: str) -> None:
        self.headers = {"Authorization": f"Bearer {access_token}"}

    async def list_upcoming_events(self, time_min: datetime, time_max: datetime) -> list[dict[str, Any]]:
        params = {
            "timeMin": time_min.isoformat(),
            "timeMax": time_max.isoformat(),
            "singleEvents": "true",
            "orderBy": "startTime",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{self.BASE_URL}/calendars/primary/events", headers=self.headers, params=params)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Google Calendar list failed.", code="GOOGLE_CALENDAR_ERROR")
            return resp.json().get("items", [])

    async def create_event(
        self,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
    ) -> dict[str, Any]:
        payload = {
            "summary": title,
            "description": description or "",
            "start": {"dateTime": start_time.isoformat()},
            "end": {"dateTime": end_time.isoformat()},
        }
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(f"{self.BASE_URL}/calendars/primary/events", headers=self.headers, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Google Calendar event creation failed.", code="GOOGLE_CALENDAR_ERROR")
            return resp.json()

    async def delete_event(self, external_event_id: str) -> None:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.delete(
                f"{self.BASE_URL}/calendars/primary/events/{external_event_id}",
                headers=self.headers,
            )
            if resp.status_code not in (200, 204, 404):
                raise ProviderUnavailableError("Google Calendar event deletion failed.", code="GOOGLE_CALENDAR_ERROR")
