"""Google Calendar through a service account, over its REST API.

https://developers.google.com/workspace/calendar/api/v3/reference
"""

import asyncio
from datetime import datetime
from urllib.parse import quote

import httpx
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2 import service_account

API = "https://www.googleapis.com/calendar/v3"
SCOPES = ["https://www.googleapis.com/auth/calendar"]


class CalendarError(Exception):
    pass


class GoogleCalendar:
    def __init__(
        self, key_file: str, timeout: float, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._key_file = key_file
        self._timeout = timeout
        self._transport = transport
        self._credentials = None

    def _token(self) -> str:
        if self._credentials is None:
            self._credentials = service_account.Credentials.from_service_account_file(
                self._key_file, scopes=SCOPES
            )
        if not self._credentials.valid:
            self._credentials.refresh(Request())
        return self._credentials.token

    async def _post(self, path: str, body: dict) -> httpx.Response:
        try:
            token = await asyncio.to_thread(self._token)
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as http:
                return await http.post(
                    f"{API}{path}", json=body, headers={"Authorization": f"Bearer {token}"}
                )
        except (httpx.HTTPError, GoogleAuthError, OSError, ValueError) as error:
            raise CalendarError(type(error).__name__) from error

    async def busy(
        self, calendar_id: str, start: datetime, end: datetime
    ) -> list[tuple[datetime, datetime]]:
        response = await self._post(
            "/freeBusy",
            {
                "timeMin": start.isoformat(),
                "timeMax": end.isoformat(),
                "items": [{"id": calendar_id}],
            },
        )
        if response.status_code != 200:
            raise CalendarError(f"free/busy returned {response.status_code}")
        calendar = response.json().get("calendars", {}).get(calendar_id, {})
        # A calendar that is not shared with the service account is reported here, not by status.
        if "errors" in calendar or "busy" not in calendar:
            raise CalendarError("the calendar cannot be read")
        return [
            (datetime.fromisoformat(slot["start"]), datetime.fromisoformat(slot["end"]))
            for slot in calendar["busy"]
        ]

    async def add_event(
        self, calendar_id: str, event_id: str, summary: str, start: datetime, end: datetime
    ) -> str:
        """`event_id` is ours (hex), so sending the same booking twice cannot make two events."""
        response = await self._post(
            f"/calendars/{quote(calendar_id, safe='')}/events",
            {
                "id": event_id,
                "summary": summary,
                "start": {"dateTime": start.isoformat()},
                "end": {"dateTime": end.isoformat()},
            },
        )
        if response.status_code not in (200, 409):  # 409: this event already exists
            raise CalendarError(f"creating the event returned {response.status_code}")
        return event_id
