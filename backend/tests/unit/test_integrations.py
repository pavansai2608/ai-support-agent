"""Razorpay and Google Calendar calls against a mock of each server."""

import base64
import json
from datetime import datetime

import httpx
import pytest

from backend.integrations.calendar import CalendarError, GoogleCalendar
from backend.integrations.payments import (
    PaymentError,
    Razorpay,
    customer_fields,
    valid_signature,
)
from backend.settings import Settings

START = datetime.fromisoformat("2026-12-29T17:00:00+05:30")
END = datetime.fromisoformat("2026-12-29T17:30:00+05:30")


def answering(status: int, body: dict, seen: list) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    return httpx.MockTransport(handle)


@pytest.mark.anyio
async def test_payment_link_is_requested_in_paise():
    seen = []
    reply = {"id": "plink_1", "short_url": "https://rzp.io/i/abc", "status": "created"}
    razorpay = Razorpay("rzp_test_key", "secret", 5, answering(200, reply, seen))
    link = await razorpay.create_link(50000, "ref1", "Dentist", "98765 43210, a@example.com")

    assert (link.id, link.url) == ("plink_1", "https://rzp.io/i/abc")
    sent = json.loads(seen[0].content)
    assert (sent["amount"], sent["currency"], sent["reference_id"]) == (50000, "INR", "ref1")
    assert sent["customer"] == {"contact": "9876543210", "email": "a@example.com"}
    assert sent["notify"] == {"sms": False, "email": False}
    credentials = base64.b64decode(seen[0].headers["authorization"].split()[1])
    assert credentials == b"rzp_test_key:secret"


@pytest.mark.anyio
async def test_refused_payment_link_is_an_error():
    razorpay = Razorpay("rzp_test_key", "secret", 5, answering(400, {"error": {}}, []))
    with pytest.raises(PaymentError):
        await razorpay.create_link(50000, "ref1", "Dentist", "")


@pytest.mark.anyio
async def test_a_link_is_looked_up_by_its_id():
    seen = []
    razorpay = Razorpay("rzp_test_key", "secret", 5, answering(200, {"id": "plink_1"}, seen))
    assert await razorpay.fetch_link("plink_1") == {"id": "plink_1"}
    assert (seen[0].method, seen[0].url.path) == ("GET", "/v1/payment_links/plink_1")


@pytest.mark.anyio
@pytest.mark.parametrize("status", [400, 404])
async def test_a_link_razorpay_does_not_know_is_none(status):
    razorpay = Razorpay("rzp_test_key", "secret", 5, answering(status, {"error": {}}, []))
    assert await razorpay.fetch_link("plink_1") is None


@pytest.mark.anyio
@pytest.mark.parametrize("status", [401, 429, 500])
async def test_a_failed_lookup_is_an_error_not_an_unknown_link(status):
    razorpay = Razorpay("rzp_test_key", "secret", 5, answering(status, {"error": {}}, []))
    with pytest.raises(PaymentError):
        await razorpay.fetch_link("plink_1")


def test_unusable_phone_numbers_are_left_out():
    assert customer_fields("12") == {}


def test_only_razorpay_test_keys_are_accepted():
    with pytest.raises(ValueError, match="test keys"):
        Settings(razorpay_key_id="rzp_live_abc")


def test_webhook_signature():
    # HMAC-SHA256 of the body with the secret, in hex.
    good = "88aab3ede8d3adf94d26ab90d3bafd4a2083070c3bcce9c014ee04a443847c0b"
    assert valid_signature("secret", b"hello", good)
    assert not valid_signature("secret", b"hello!", good)
    assert not valid_signature("other", b"hello", good)
    assert not valid_signature("secret", b"hello", "नहीं")


def calendar(status: int, body: dict, seen: list) -> GoogleCalendar:
    client = GoogleCalendar("unused.json", 5, answering(status, body, seen))
    client._token = lambda: "token"  # signing in needs a real service account file
    return client


@pytest.mark.anyio
async def test_busy_times_are_read():
    seen = []
    body = {
        "calendars": {
            "cal": {"busy": [{"start": "2026-12-29T11:30:00Z", "end": "2026-12-29T12:00:00Z"}]}
        }
    }
    busy = await calendar(200, body, seen).busy("cal", START, END)
    assert busy[0][0] == START
    assert seen[0].headers["authorization"] == "Bearer token"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "body"),
    [(500, {}), (200, {"calendars": {"cal": {"errors": [{"reason": "notFound"}]}}}), (200, {})],
)
async def test_unreadable_calendar_is_an_error_not_an_empty_one(status, body):
    with pytest.raises(CalendarError):
        await calendar(status, body, []).busy("cal", START, END)


@pytest.mark.anyio
async def test_event_is_created_once_under_our_own_id():
    seen = []
    client = calendar(409, {}, seen)  # already there
    assert await client.add_event("a@b", "0f" * 16, "Dentist", START, END) == "0f" * 16
    assert seen[0].url.raw_path == b"/calendar/v3/calendars/a%40b/events"
    assert json.loads(seen[0].content)["start"] == {"dateTime": "2026-12-29T17:00:00+05:30"}
    with pytest.raises(CalendarError):
        await calendar(403, {}, []).add_event("a@b", "0f" * 16, "Dentist", START, END)


@pytest.mark.anyio
async def test_missing_key_file_is_a_calendar_error():
    with pytest.raises(CalendarError):
        await GoogleCalendar("/nonexistent.json", 5).busy("cal", START, END)
