"""The chat widget in a real browser, against the running stack.

Where a test needs one particular reply (a booking slip, a failure), the reply is stubbed in the
browser, so no model is called. The last test uses the real model.
"""

import os
import re
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Page, Route, expect

from backend.tests.e2e.pacing import stay_under_model_rate_limits
from backend.tests.e2e.test_answers import API, create_business, wait_until_imported

pytestmark = pytest.mark.e2e

SITE = os.environ.get("E2E_FRONTEND_URL", "http://localhost:3000")
CONVERSATION = "11111111-1111-1111-1111-111111111111"


@pytest.fixture(scope="module")
def widget_key() -> str:
    return create_business("Sunrise Family Clinic")["widget_key"]


def reply(text: str, **extra) -> dict:
    return {
        "conversation_id": CONVERSATION,
        "reply": text,
        "language": "en",
        "intent": "faq",
        "route": "faq",
        "citations": [],
        "ticket": None,
        "booking": None,
    } | extra


def stub_chat(page: Page, *answers: tuple[int, dict]) -> list[str]:
    """Answers the chat calls in order and records what was sent."""
    queue, sent = list(answers), []

    def handle(route: Route) -> None:
        if route.request.method != "POST":
            return route.fallback()
        sent.append(route.request.post_data_json["message"])
        status, body = queue.pop(0)
        headers = {"Access-Control-Allow-Origin": SITE}
        route.fulfill(status=status, json=body, headers=headers)

    page.route("**/v1/chat", handle)
    return sent


def open_widget(page: Page, key: str) -> None:
    page.goto(f"{SITE}/widget?key={key}")
    expect(page.get_by_role("heading", name="Sunrise Family Clinic")).to_be_visible()


def type_and_send(page: Page, message: str) -> None:
    page.get_by_label("Your message").fill(message)
    page.get_by_role("button", name="Send", exact=True).click()


def test_the_button_on_a_website_opens_and_closes_the_chat(page: Page, widget_key: str):
    page.goto(f"{SITE}/demo?key={widget_key}")
    button = page.get_by_role("button", name="Ask us")
    button.click()
    chat = page.frame_locator("#support-chat-frame")
    expect(chat.get_by_role("heading", name="Sunrise Family Clinic")).to_be_visible()
    expect(button).to_have_attribute("aria-expanded", "true")

    chat.get_by_role("button", name="Close chat").click()
    expect(page.locator("#support-chat-frame")).to_be_hidden()

    button.click()
    chat.get_by_label("Your message").press("Escape")
    expect(page.locator("#support-chat-frame")).to_be_hidden()
    expect(button).to_be_focused()


def test_on_a_phone_the_chat_fills_the_screen(page: Page, widget_key: str):
    page.set_viewport_size({"width": 375, "height": 740})
    page.goto(f"{SITE}/demo?key={widget_key}")
    page.get_by_role("button", name="Ask us").click()
    box = page.locator("#support-chat-frame").bounding_box()
    assert box == {"x": 0, "y": 0, "width": 375, "height": 740}


def test_a_key_that_does_not_work_says_so_and_offers_no_input(page: Page):
    page.goto(f"{SITE}/widget?key=pk_not-a-real-key-0000")
    expect(page.get_by_role("heading", name="This chat is not set up")).to_be_visible()
    expect(page.get_by_label("Your message")).to_have_count(0)


def test_when_the_server_cannot_be_reached_it_says_so_and_can_retry(page: Page, widget_key: str):
    page.route("**/v1/widget-info", lambda route: route.abort())
    page.goto(f"{SITE}/widget?key={widget_key}")
    expect(page.get_by_text("The chat could not connect")).to_be_visible()
    expect(page.get_by_role("button", name="Send", exact=True)).to_be_disabled()
    page.unroute("**/v1/widget-info")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", name="Sunrise Family Clinic")).to_be_visible()


def test_a_suggested_question_is_sent_and_the_answer_shows_its_source(page: Page, widget_key: str):
    source = {"number": 1, "source": "fees.pdf", "page": 2, "url": None}
    sent = stub_chat(page, (200, reply("We open at 9:00 AM.", citations=[source])))
    open_widget(page, widget_key)
    page.get_by_role("button", name="When are you open?").click()
    expect(page.get_by_role("log")).to_contain_text("We open at 9:00 AM.")
    expect(page.get_by_text("fees.pdf, page 2")).to_be_visible()
    assert sent == ["When are you open?"]


def test_reply_text_is_shown_as_text_never_run(page: Page, widget_key: str):
    hostile = '<img src=x onerror="window.ran=1">'
    bad_link = {"number": 1, "source": "page", "page": None, "url": "javascript:window.ran=1"}
    stub_chat(page, (200, reply(hostile, citations=[bad_link])))
    open_widget(page, widget_key)
    type_and_send(page, "hello")
    expect(page.get_by_role("log")).to_contain_text(hostile)
    expect(page.get_by_role("log").locator("img, a")).to_have_count(0)
    assert page.evaluate("window.ran") is None


def test_a_booking_is_shown_as_a_slip_and_confirmed_with_one_tap(page: Page, widget_key: str):
    slip = {"service": "Dentist", "date": "30-12-2026", "time": "5:00 PM", "price": "Rs. 300"}
    asked = slip | {"state": "confirm", "reference": None, "payment_url": None}
    made = slip | {"state": "booked", "reference": "AB12CD34"}
    made["payment_url"] = "https://payments.example.com/pay/1"
    sent = stub_chat(
        page,
        (200, reply("Shall I book it?", booking=asked)),
        (200, reply("Booked.", booking=made)),
    )
    open_widget(page, widget_key)
    type_and_send(page, "dentist tomorrow 5 pm")
    page.get_by_role("button", name="Yes, book it").click()

    booked = page.get_by_role("region", name="Booked")
    expect(booked).to_contain_text("AB12CD34")
    expect(booked.get_by_role("link", name="Pay Rs. 300")).to_have_attribute(
        "href", "https://payments.example.com/pay/1"
    )
    # The earlier slip can no longer be answered.
    expect(page.get_by_role("button", name="Yes, book it")).to_have_count(0)
    assert sent == ["dentist tomorrow 5 pm", "yes"]


def test_a_failed_message_can_be_sent_again(page: Page, widget_key: str):
    sent = stub_chat(page, (429, {"detail": "slow down"}), (200, reply("Here you are.")))
    open_widget(page, widget_key)
    type_and_send(page, "What are the fees?")
    expect(page.get_by_role("alert").filter(has_text="Too many messages")).to_be_visible()
    page.get_by_role("button", name="Send again").click()
    expect(page.get_by_role("log")).to_contain_text("Here you are.")
    expect(page.get_by_role("log").get_by_text("What are the fees?")).to_have_count(1)
    assert sent == ["What are the fees?", "What are the fees?"]


def test_the_conversation_survives_a_reload(page: Page, widget_key: str):
    stub_chat(page, (200, reply("Yes, we are.")))
    open_widget(page, widget_key)
    type_and_send(page, "Are you open on Saturday?")
    expect(page.get_by_role("log")).to_contain_text("Yes, we are.")
    page.reload()
    expect(page.get_by_role("log")).to_contain_text("Yes, we are.")


@pytest.mark.skipif(
    not (os.environ.get("GROQ_API_KEY") and os.environ.get("GEMINI_API_KEY")),
    reason="SKIPPED, NOT PASSED: real-model tests need GROQ_API_KEY and GEMINI_API_KEY",
)
def test_a_real_question_is_answered_in_the_widget(page: Page):
    business = create_business("Sunrise Family Clinic")
    headers = {"Authorization": f"Bearer {business['api_key']}"}
    pdf = Path("evals/documents/synthetic_clinic.pdf").read_bytes()
    files = {"file": ("synthetic_clinic.pdf", pdf, "application/pdf")}
    uploaded = httpx.post(f"{API}/v1/documents/pdf", files=files, headers=headers)
    wait_until_imported(headers, uploaded.json())
    stay_under_model_rate_limits()
    open_widget(page, business["widget_key"])
    type_and_send(page, "How much is a dentist consultation?")
    expect(page.get_by_role("log")).to_contain_text(re.compile(r"300"), timeout=60_000)
