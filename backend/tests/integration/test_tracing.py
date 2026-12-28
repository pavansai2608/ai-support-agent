"""What would be uploaded to LangSmith, caught before it leaves the machine."""

import pytest
import requests
from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith.utils import get_env_var, tracing_is_enabled
from pydantic import SecretStr

from backend.observability.tracing import anonymise, build_tracer
from backend.tests.integration.test_documents_and_chat import route
from backend.tests.integration.test_whatsapp_and_voice import (  # noqa: F401
    SENDER,
    outbox,
    slug_of,
    speak,
)

pytestmark = pytest.mark.integration

PHONE = "9123456780"
EMAIL = "asha@example.com"


class Recorder(requests.Session):
    def __init__(self) -> None:
        super().__init__()
        self.bodies: list[bytes] = []

    def request(self, method, url, *args, **kwargs):
        data = kwargs.get("data") or b""
        self.bodies.append(data.encode() if isinstance(data, str) else data)
        response = requests.Response()
        response.status_code, response._content, response.url = 200, b"{}", url
        return response


def trace_into(harness, recorder) -> None:
    settings = harness.services.settings.model_copy(
        update={"langsmith_api_key": SecretStr("test-key-not-real")}
    )
    harness.services.tracer = build_tracer(settings, session=recorder, batch=False)


def test_each_step_is_traced_without_personal_data(harness, outbox):  # noqa: F811
    business = harness.business("Sunrise Family Clinic")
    harness.use_router(route("handoff"))
    recorder = Recorder()
    trace_into(harness, recorder)
    message = f"Please call me on {PHONE} or write to {EMAIL}"

    # One message typed into chat, and one call that carries the caller's number.
    reply = harness.client.post("/v1/chat", json={"message": message}, headers=business.widget)
    assert reply.status_code == 200, reply.text
    assert speak(harness, slug_of(harness, business), message).status_code == 200
    wait_for_all_tracers()

    sent = b"\n".join(recorder.bodies)
    for step in (b"input_check", b"route", b"handoff"):
        assert step in sent
    assert b"[PHONE_1]" in sent or b"[EMAIL_1]" in sent
    for secret in (PHONE, EMAIL, SENDER):
        assert secret.encode() not in sent


def test_sender_and_contact_are_dropped_even_when_no_pattern_matches():
    foreign = "447911123456"  # a caller number with no "+" looks like any other long number
    data = {"sender": foreign, "steps": [{"contact": foreign, "message": f"mail {EMAIL}"}]}
    sent = anonymise(data)
    assert foreign not in str(sent) and EMAIL not in str(sent)
    assert sent["sender"] == "[PRIVATE]" and sent["steps"][0]["contact"] == "[PRIVATE]"


def test_without_a_key_there_is_no_tracer(harness):
    assert build_tracer(harness.services.settings) is None


def test_the_environment_alone_cannot_turn_tracing_on(harness, monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    get_env_var.cache_clear()
    build_tracer(harness.services.settings)
    assert not tracing_is_enabled()
    get_env_var.cache_clear()
