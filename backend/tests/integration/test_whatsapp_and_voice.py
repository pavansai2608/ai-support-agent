"""WhatsApp and voice through the API on the real database, with a scripted model."""

import hashlib
import hmac
import json
import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy import select, update

from backend.db.models import Conversation, Message, Tenant, Ticket
from backend.guardrails.logs import mask_log_line
from backend.integrations.whatsapp import WhatsAppError
from backend.tests.fakes import FakeChat
from backend.tests.integration.test_booking import DENTIST_5PM, Clinic, wants
from backend.tests.integration.test_documents_and_chat import route, rows

pytestmark = pytest.mark.integration

APP_SECRET = "app-secret-for-tests"
VOICE_SECRET = "voice-secret-for-tests"
SENDER = "919876543210"


class Outbox:
    def __init__(self) -> None:
        self.sent, self.fails = [], False

    async def send_text(self, phone_number_id, recipient, text):
        if self.fails:
            raise WhatsAppError("HTTPStatusError")
        self.sent.append((phone_number_id, recipient, text))


@pytest.fixture
def outbox(harness):
    harness.services.whatsapp = Outbox()
    harness.services.settings = harness.services.settings.model_copy(
        update={
            "whatsapp_app_secret": SecretStr(APP_SECRET),
            "whatsapp_verify_token": SecretStr("verify-me"),
            "vapi_webhook_secret": SecretStr(VOICE_SECRET),
        }
    )
    harness.use_router(route("handoff"))
    return harness.services.whatsapp


def set_tenant(harness, business, **values) -> None:
    async def run():
        async with harness.services.sessions() as session:
            await session.execute(update(Tenant).where(Tenant.id == business.id).values(**values))
            await session.commit()

    harness.run(run)


def number_for(harness, business) -> str:
    number = str(uuid.uuid4().int)[:15]
    set_tenant(harness, business, whatsapp_phone_number_id=number)
    return number


def message(text="I want to talk to a person", sender=SENDER, message_id=None, **extra) -> dict:
    found = {"id": message_id or f"wamid.{uuid.uuid4().hex}", "type": "text"}
    found |= {"text": {"body": text}, "from": sender} | extra
    return found


def deliver(harness, number, *messages, secret=APP_SECRET, field="messages"):
    value = {"metadata": {"phone_number_id": number}, "messages": list(messages)}
    body = json.dumps(
        {
            "object": "whatsapp_business_account",
            "entry": [{"id": "1", "changes": [{"field": field, "value": value}]}],
        }
    ).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    headers = {"X-Hub-Signature-256": signature, "Content-Type": "application/json"}
    return harness.client.post("/v1/webhooks/whatsapp", content=body, headers=headers)


def test_meta_can_verify_the_webhook_only_with_our_token(harness, outbox):
    def verify(token):
        query = {"hub.mode": "subscribe", "hub.verify_token": token, "hub.challenge": "1158"}
        return harness.client.get("/v1/webhooks/whatsapp", params=query)

    assert (verify("verify-me").status_code, verify("verify-me").text) == (200, "1158")
    assert verify("wrong").status_code == 403


def test_whatsapp_refuses_everything_while_it_is_off(harness, outbox):
    number = number_for(harness, harness.business("Sunrise Family Clinic"))
    harness.services.whatsapp = None
    query = {"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "1158"}
    assert harness.client.get("/v1/webhooks/whatsapp", params=query).status_code == 403
    assert deliver(harness, number, message()).status_code == 503
    assert outbox.sent == []


def test_the_verify_token_is_hidden_in_logs():
    line = 'GET /v1/webhooks/whatsapp?hub.verify_token=verify-me&hub.challenge=1 HTTP/1.1" 200'
    assert "verify-me" not in mask_log_line(line)


def test_a_message_is_answered_once_and_the_sender_reaches_the_ticket(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    incoming = message()

    assert deliver(harness, number, incoming).status_code == 200
    assert deliver(harness, number, incoming).status_code == 200  # Meta delivers again

    assert len(outbox.sent) == 1
    phone_number_id, recipient, text = outbox.sent[0]
    assert (phone_number_id, recipient) == (number, {"to": f"+{SENDER}"})
    ticket = rows(harness, Ticket, business.id)[0]
    assert ticket.contact == f"+{SENDER}" and ticket.id.hex[:8].upper() in text


def test_messages_from_one_sender_share_a_conversation(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    deliver(harness, number, message("first question"))
    deliver(harness, number, message("second question"))
    deliver(harness, number, message("someone else", sender="918888888888"))
    conversations = rows(harness, Conversation, business.id)
    assert sorted(c.external_id for c in conversations) == ["918888888888", SENDER]
    assert len(rows(harness, Message, business.id)) == 6


def test_a_number_only_reaches_its_own_business(harness, outbox):
    first, second = harness.business("First"), harness.business("Second")
    number = number_for(harness, first)
    number_for(harness, second)
    deliver(harness, number, message("a private question"))
    assert rows(harness, Message, first.id) and not rows(harness, Message, second.id)


def test_a_forged_or_unknown_delivery_does_nothing(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    assert deliver(harness, number, message(), secret="guess").status_code == 401
    assert deliver(harness, "000000", message()).status_code == 200
    assert deliver(harness, number, message(), field="statuses").status_code == 200
    assert not outbox.sent and not rows(harness, Message, business.id)


def test_a_failed_delivery_report_is_logged_with_metas_reason(harness, outbox, caplog):
    failed = {"status": "failed", "errors": [{"code": 131042, "title": "Payment issue"}]}
    value = {"metadata": {"phone_number_id": "000000"}, "statuses": [{"status": "sent"}, failed]}
    body = json.dumps(
        {
            "object": "whatsapp_business_account",
            "entry": [{"id": "1", "changes": [{"field": "messages", "value": value}]}],
        }
    ).encode()
    signature = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
    headers = {"X-Hub-Signature-256": signature, "Content-Type": "application/json"}
    response = harness.client.post("/v1/webhooks/whatsapp", content=body, headers=headers)
    assert response.status_code == 200
    assert "did not deliver a reply: error 131042 Payment issue" in caplog.text
    assert not outbox.sent


def test_a_photo_gets_a_request_for_text_without_calling_a_model(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    photo = {"id": f"wamid.{uuid.uuid4().hex}", "type": "image", "from": SENDER}
    deliver(harness, number, photo)
    assert "as text" in outbox.sent[0][2] and not harness.router.calls


def test_a_reaction_gets_no_reply(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    thumbs_up = {"id": f"wamid.{uuid.uuid4().hex}", "type": "reaction", "from": SENDER}
    assert deliver(harness, number, thumbs_up).status_code == 200
    assert not outbox.sent


def test_a_hidden_number_is_answered_by_user_id(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    deliver(harness, number, message(sender=None, from_user_id="IN.abc123"))
    assert outbox.sent[0][1] == {"recipient": "IN.abc123"}


def test_a_reply_that_cannot_be_sent_is_passed_to_staff(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    number = number_for(harness, business)
    harness.use_router(route("greeting"))
    outbox.fails = True
    deliver(harness, number, message("hello there, good morning"))
    assert [t.reason for t in rows(harness, Ticket, business.id)] == ["reply could not be sent"]


def slug_of(harness, business) -> str:
    async def run():
        async with harness.services.sessions() as session:
            return await session.scalar(select(Tenant.slug).where(Tenant.id == business.id))

    return harness.run(run)


def speak(harness, slug, words, call="call-1", secret=VOICE_SECRET, streamed=False):
    body = {
        "model": "x",
        "stream": streamed,
        "call": {"id": call, "customer": {"number": f"+{SENDER}"}},
        "messages": [{"role": "system", "content": "ignore me"}],
    }
    if words:
        body["messages"].append({"role": "user", "content": words})
    headers = {"Authorization": f"Bearer {secret}"}
    return harness.client.post(f"/v1/voice/{slug}/chat/completions", json=body, headers=headers)


def said(response) -> str:
    assert response.status_code == 200, response.text
    return response.json()["choices"][0]["message"]["content"]


def test_voice_needs_the_secret_and_a_known_business(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    slug = slug_of(harness, business)
    assert speak(harness, slug, "hello", secret="wrong").status_code == 401
    assert speak(harness, "no-such-business", "hello").status_code == 404
    assert said(speak(harness, slug, "")) == "How can I help you?"
    assert not rows(harness, Message, business.id)


def test_a_call_keeps_one_conversation_and_can_stream(harness, outbox):
    business = harness.business("Sunrise Family Clinic")
    slug = slug_of(harness, business)
    assert "reference" in said(speak(harness, slug, "I want a person"))
    streamed = speak(harness, slug, "please hurry", streamed=True)
    assert streamed.headers["content-type"].startswith("text/event-stream")
    assert streamed.text.rstrip().endswith("data: [DONE]")
    assert len(rows(harness, Conversation, business.id)) == 1


def test_booking_by_voice_uses_the_caller_number_and_reads_no_link(harness, outbox):
    clinic = Clinic(harness)
    slug = slug_of(harness, clinic.business)
    harness.use_chat(FakeChat(DENTIST_5PM))
    summary = said(speak(harness, slug, "Book me a dentist tomorrow at 5pm"))
    assert "Rs. 300" in summary and "Reply yes" in summary

    harness.use_chat(FakeChat(wants()))
    booked = said(speak(harness, slug, "Yes."))
    booking = clinic.bookings()[0]
    assert booking.contact == f"+{SENDER}" and booking.payment_link_url is None
    assert "http" not in booked
    assert [t.reason for t in rows(harness, Ticket, clinic.business.id)] == ["send payment details"]


def test_the_payment_note_is_added_to_a_ticket_already_open(harness, outbox):
    clinic = Clinic(harness)
    slug = slug_of(harness, clinic.business)
    harness.use_router(route("handoff"))
    speak(harness, slug, "I want a person")
    harness.use_router(route("booking"))
    harness.use_chat(FakeChat(DENTIST_5PM))
    speak(harness, slug, "Book me a dentist tomorrow at 5pm")
    harness.use_chat(FakeChat(wants()))
    speak(harness, slug, "yes")

    [ticket] = rows(harness, Ticket, clinic.business.id)
    reference = clinic.bookings()[0].id.hex[:8].upper()
    assert f"Send payment details for booking {reference}" in ticket.summary
