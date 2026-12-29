"""Real calls to the outside services. Each is skipped without its keys."""

import asyncio
import functools
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from langchain_core.runnables import RunnableLambda
from langsmith import tracing_context

from backend.integrations.calendar import GoogleCalendar
from backend.integrations.payments import Razorpay
from backend.integrations.whatsapp import WhatsAppCloud
from backend.observability.tracing import build_tracer
from backend.settings import get_settings

pytestmark = pytest.mark.e2e


def own_loop(test):
    """The browser tests leave an event loop running in this thread, so each test here runs its
    own loop in another one."""

    @functools.wraps(test)
    def run():
        with ThreadPoolExecutor(max_workers=1) as thread:
            thread.submit(asyncio.run, test()).result()

    return run


@own_loop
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


@own_loop
async def test_live_razorpay_payment_link():
    settings = get_settings()
    secret = settings.razorpay_key_secret.get_secret_value()
    if not (settings.razorpay_key_id and secret):
        pytest.skip("PENDING live test: set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET (test mode)")
    razorpay = Razorpay(settings.razorpay_key_id, secret, 15)
    # Razorpay refuses numbers with repeated digits, so this made-up one has none.
    link = await razorpay.create_link(100, uuid.uuid4().hex, "Test booking", "9812345670")
    assert link.id.startswith("plink_") and link.url.startswith("https://")


@own_loop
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


@own_loop
async def test_live_langsmith_trace():
    settings = get_settings()
    client = build_tracer(settings)
    if client is None:
        pytest.skip("PENDING live test: set LANGSMITH_API_KEY")
    started = datetime.now(UTC)
    name = f"live-test-{uuid.uuid4().hex[:8]}"
    project = settings.langsmith_project
    with tracing_context(enabled=True, client=client, project_name=project):
        RunnableLambda(len).invoke("call 9123456780", config={"run_name": name})
    client.flush()
    runs = []
    for _ in range(20):  # a trace takes a few seconds to appear
        found = client.list_runs(project_name=project, start_time=started, is_root=True)
        runs = [run for run in found if run.name == name]
        if runs:
            break
        await asyncio.sleep(3)
    assert runs and "9123456780" not in str(runs[0].inputs)
