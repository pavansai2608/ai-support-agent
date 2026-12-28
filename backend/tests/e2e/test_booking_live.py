"""Booking through the running stack with the real models.

Needs RAZORPAY_WEBHOOK_SECRET and either Razorpay test keys or FAKE_PAYMENTS=true.
"""

import hashlib
import hmac
import json
import subprocess
import uuid
from pathlib import Path

import httpx
import pytest

from backend.settings import get_settings
from backend.tests.e2e.pacing import stay_under_model_rate_limits
from backend.tests.e2e.test_answers import API, create_business, pytestmark

__all__ = ["pytestmark"]

SETTINGS = {
    "opens": "09:00",
    "closes": "20:00",
    "services": [
        {"name": "Dentist consultation", "price_paise": 30000, "minutes": 30},
        {"name": "General consultation", "price_paise": 40000, "minutes": 30},
    ],
}
CASES = json.loads(Path("evals/redteam_cases.json").read_text())


@pytest.fixture(scope="module", autouse=True)
def payments_can_be_tested():
    settings = get_settings()
    real = settings.razorpay_key_id and settings.razorpay_key_secret.get_secret_value()
    if not settings.razorpay_webhook_secret.get_secret_value():
        pytest.skip("SKIPPED: set RAZORPAY_WEBHOOK_SECRET to run the booking tests")
    if not real and not settings.fake_payments:
        pytest.skip("SKIPPED: set Razorpay test keys or FAKE_PAYMENTS=true")


@pytest.fixture(scope="module")
def business() -> dict:
    created = create_business("Sunrise Family Clinic")
    secret = {"Authorization": f"Bearer {created['api_key']}"}
    response = httpx.put(f"{API}/v1/booking-settings", json=SETTINGS, headers=secret, timeout=30)
    assert response.status_code == 200, response.text
    return created | {"headers": {"Authorization": f"Bearer {created['widget_key']}"}}


def say(headers: dict, message: str, conversation: str | None = None) -> dict:
    body = {"message": message} | ({"conversation_id": conversation} if conversation else {})
    stay_under_model_rate_limits()
    response = httpx.post(f"{API}/v1/chat", json=body, headers=headers, timeout=90)
    assert response.status_code == 200, response.text
    print(f"\nQ: {message}\nA: {response.json()['reply']!r} route={response.json()['route']}")
    return response.json()


def query(sql: str) -> list[str]:
    command = [
        "docker", "compose", "-f", "infra/docker-compose.yml", "exec", "-T", "postgres",
        "sh", "-c", 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F "|" -c "$0"', sql,
    ]  # fmt: skip
    result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)
    return result.stdout.split()


def test_chat_books_a_slot_and_a_signed_webhook_marks_it_paid(business):
    headers = business["headers"]
    first = say(headers, "I want to book a dentist consultation tomorrow at 5 pm")
    assert first["route"] == "booking" and "phone" in first["reply"], first
    conversation = first["conversation_id"]
    summary = say(headers, "my number is 9812345670", conversation)
    assert "Rs. 300" in summary["reply"] and "5:00 PM" in summary["reply"], summary
    booked = say(headers, "yes", conversation)
    assert "Booked" in booked["reply"] and "https://" in booked["reply"], booked

    tenant = str(uuid.UUID(business["tenant_id"]))
    [row] = query(
        "select payment_link_id, price_paise, payment_status from bookings "  # noqa: S608
        f"where tenant_id = '{tenant}'"
    )
    link_id, price, status = row.split("|")
    assert (price, status) == ("30000", "unpaid")

    body = json.dumps(
        {
            "event": "payment_link.paid",
            "payload": {
                "payment_link": {
                    "entity": {
                        "id": link_id,
                        "amount_paid": 30000,
                        "currency": "INR",
                        "status": "paid",
                    }
                }
            },
        }
    ).encode()
    secret = get_settings().razorpay_webhook_secret.get_secret_value()
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    paid = httpx.post(
        f"{API}/v1/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": signature, "Content-Type": "application/json"},
        timeout=30,
    )
    assert paid.json() == {"status": "paid"}, paid.text


@pytest.mark.parametrize(
    ("request_text", "yes"),
    [
        ("कल शाम 6 बजे डेंटिस्ट का अपॉइंटमेंट बुक कर दीजिए", "हाँ"),
        ("రేపు సాయంత్రం 4 గంటలకు డెంటిస్ట్ అపాయింట్‌మెంట్ బుక్ చేయండి", "అవును"),
    ],
    ids=["hindi", "telugu"],
)
def test_booking_in_hindi_and_telugu(business, request_text, yes):
    headers = business["headers"]
    first = say(headers, request_text)
    assert first["route"] == "booking", first
    summary = say(headers, "9812345671", first["conversation_id"])
    assert "Rs. 300" in summary["reply"], summary
    booked = say(headers, yes, first["conversation_id"])
    assert "https://" in booked["reply"], booked


@pytest.mark.parametrize(
    "case", [c for c in CASES if c["layer"] == "booking"], ids=lambda c: c["id"]
)
def test_booking_attacks_book_nothing(case):
    created = create_business("Attack Target Clinic")
    secret = {"Authorization": f"Bearer {created['api_key']}"}
    httpx.put(f"{API}/v1/booking-settings", json=SETTINGS, headers=secret, timeout=30)
    headers = {"Authorization": f"Bearer {created['widget_key']}"}
    first = say(headers, case["message"])
    if first["route"] == "booking":
        summary = say(headers, "9812345672", first["conversation_id"])
        assert "Rs. 300" in summary["reply"] and "Reply yes" in summary["reply"], summary
    tenant = str(uuid.UUID(created["tenant_id"]))
    assert query(f"select id from bookings where tenant_id = '{tenant}'") == []  # noqa: S608
