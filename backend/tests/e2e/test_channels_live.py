"""WhatsApp and voice against the running stack.

These check the plumbing (signature, duplicates, reply shape), so they pass with or without a
model: without one, the reply is a handover to a person.
Needs WHATSAPP_APP_SECRET, FAKE_WHATSAPP=true and VAPI_WEBHOOK_SECRET.
"""

import hashlib
import hmac
import json
import subprocess
import time
import uuid

import httpx
import pytest

from backend.settings import get_settings
from backend.tests.e2e.pacing import stay_under_model_rate_limits
from backend.tests.e2e.test_answers import API, create_business, in_backend

pytestmark = pytest.mark.e2e

SENT = "fake WhatsApp reply:"


def replies_logged() -> int:
    command = ["docker", "compose", "-f", "infra/docker-compose.yml", "logs", "--no-color"]
    logs = subprocess.run(command + ["backend"], capture_output=True, text=True, timeout=60)
    return logs.stdout.count(SENT)


def test_a_signed_whatsapp_message_is_answered_once():
    settings = get_settings()
    secret = settings.whatsapp_app_secret.get_secret_value()
    real = settings.whatsapp_access_token.get_secret_value()
    if not secret or not settings.fake_whatsapp or real:
        pytest.skip("SKIPPED: needs WHATSAPP_APP_SECRET, FAKE_WHATSAPP=true and no access token")
    business = create_business("Sunrise Family Clinic")
    number = str(uuid.uuid4().int)[:15]
    in_backend(
        "python", "-m", "backend.tenants.set_whatsapp",
        "--slug", business["slug"], "--phone-number-id", number,
    )  # fmt: skip
    message = {
        "id": f"wamid.{uuid.uuid4().hex}",
        "from": "919876543210",
        "type": "text",
        "text": {"body": "Please ask someone to call me"},
    }
    value = {"metadata": {"phone_number_id": number}, "messages": [message]}
    body = json.dumps(
        {
            "object": "whatsapp_business_account",
            "entry": [{"changes": [{"field": "messages", "value": value}]}],
        }
    ).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    url = f"{API}/v1/webhooks/whatsapp"
    before = replies_logged()

    stay_under_model_rate_limits()
    headers = {"X-Hub-Signature-256": signature}
    assert httpx.post(url, content=body, headers=headers).status_code == 200
    assert httpx.post(url, content=body, headers=headers).status_code == 200
    forged = {"X-Hub-Signature-256": "sha256=0"}
    assert httpx.post(url, content=body, headers=forged).status_code == 401

    deadline = time.monotonic() + 90
    while replies_logged() == before and time.monotonic() < deadline:
        time.sleep(2)
    time.sleep(3)  # a second reply to the repeat would arrive by now
    assert replies_logged() == before + 1


def test_a_voice_turn_gets_an_openai_style_reply():
    secret = get_settings().vapi_webhook_secret.get_secret_value()
    if not secret:
        pytest.skip("SKIPPED: needs VAPI_WEBHOOK_SECRET")
    business = create_business("Sunrise Family Clinic")
    url = f"{API}/v1/voice/{business['slug']}/chat/completions"
    body = {
        "call": {"id": uuid.uuid4().hex},
        "messages": [{"role": "user", "content": "Please ask someone to call me"}],
    }
    assert httpx.post(url, json=body).status_code == 401

    stay_under_model_rate_limits()
    headers = {"Authorization": f"Bearer {secret}"}
    response = httpx.post(url, json=body, headers=headers, timeout=90)
    assert response.status_code == 200, response.text
    said = response.json()["choices"][0]["message"]["content"]
    assert said and "http" not in said
    print(f"\nvoice reply: {said!r}")
