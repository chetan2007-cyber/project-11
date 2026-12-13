from datetime import datetime
from typing import Any, Optional

import httpx

from app.core.exceptions import ProviderUnavailableError


class MicrosoftGraphCalendarClient:
    BASE_URL = "https://graph.microsoft.com/v1.0"

    def __init__(self, access_token: str) -> None:
        self.headers = {"Authorization": f"Bearer {access_token}"}

    async def list_calendar_view(self, start_dt: datetime, end_dt: datetime) -> list[dict[str, Any]]:
        params = {
            "startDateTime": start_dt.isoformat(),
            "endDateTime": end_dt.isoformat(),
            "$orderby": "start/dateTime",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{self.BASE_URL}/me/calendarView", headers=self.headers, params=params)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Microsoft Graph calendar query failed.", code="MS_GRAPH_ERROR")
            return resp.json().get("value", [])

    async def create_event(
        self,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
    ) -> dict[str, Any]:
        payload = {
            "subject": title,
            "body": {"contentType": "text", "content": description or ""},
            "start": {"dateTime": start_time.isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": end_time.isoformat(), "timeZone": "UTC"},
        }
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(f"{self.BASE_URL}/me/events", headers=self.headers, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError("Microsoft Graph event creation failed.", code="MS_GRAPH_ERROR")
            return resp.json()
