"""Real calls to Google Calendar, Razorpay test mode and WhatsApp. Skipped without their keys."""

import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from backend.integrations.calendar import GoogleCalendar
from backend.integrations.payments import Razorpay
from backend.integrations.whatsapp import WhatsAppCloud
from backend.settings import get_settings

pytestmark = pytest.mark.e2e


@pytest.mark.anyio
async def test_live_google_calendar():
    settings = get_settings()
    if not (settings.google_service_account_file and settings.google_calendar_id):
        pytest.skip("PENDING live test: set GOOGLE_SERVICE_ACCOUNT_FILE and GOOGLE_CALENDAR_ID")
    calendar = GoogleCalendar(settings.google_service_account_file, 15)
    zone = ZoneInfo(settings.business_timezone)
    start = (datetime.now(zone) + timedelta(days=30)).replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    await calendar.add_event(
        settings.google_calendar_id, uuid.uuid4().hex, "Test booking", start, end
    )
    busy = await calendar.busy(settings.google_calendar_id, start, end)
    assert busy and busy[0][0] <= start


@pytest.mark.anyio
async def test_live_razorpay_payment_link():
    settings = get_settings()
    secret = settings.razorpay_key_secret.get_secret_value()
    if not (settings.razorpay_key_id and secret):
        pytest.skip("PENDING live test: set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET (test mode)")
    razorpay = Razorpay(settings.razorpay_key_id, secret, 15)
    link = await razorpay.create_link(100, uuid.uuid4().hex, "Test booking", "9999999999")
    assert link.id.startswith("plink_") and link.url.startswith("https://")


@pytest.mark.anyio
async def test_live_whatsapp_reply():
    settings = get_settings()
    token = settings.whatsapp_access_token.get_secret_value()
    number, recipient = settings.whatsapp_phone_number_id, settings.whatsapp_test_recipient
    if not (token and number and recipient):
        pytest.skip(
            "PENDING live test: set WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID and "
            "WHATSAPP_TEST_RECIPIENT"
        )
    # The recipient must have written to the number in the last 24 hours.
    await WhatsAppCloud(token, 15).send_text(number, {"to": recipient}, "Test message")
