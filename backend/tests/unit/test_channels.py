import asyncio
import json

import httpx
import pytest

from backend.api.main import build_whatsapp
from backend.channels.voice import completion, spoken, stream
from backend.integrations.whatsapp import (
    FakeWhatsApp,
    WhatsAppCloud,
    WhatsAppError,
    valid_signature,
)
from backend.settings import Settings


def test_spoken_reply_has_no_citations_links_or_markup():
    reply = "**We open** at 9 AM [1]. See https://example.com/hours for more."
    assert spoken(reply, shorten=False) == "We open at 9 AM. See for more."


def test_a_long_answer_is_cut_to_three_sentences():
    reply = "One. Two costs Rs. 300 only. Dr. Rao is in. Four. Five."
    assert spoken(reply, shorten=True) == "One. Two costs Rs. 300 only. Dr. Rao is in."
    assert spoken(reply, shorten=False) == reply


def test_times_written_with_full_stops_stay_in_one_sentence():
    reply = "We are open from 9 a.m. to 5 p.m. on Monday to Saturday. Sunday is closed."
    assert spoken(reply, shorten=True) == reply


def test_the_stream_is_openai_shaped_and_ends_with_done():
    events = [event.removeprefix("data: ").strip() for event in stream("Hello")]
    assert events[-1] == "[DONE]"
    first, last = json.loads(events[0]), json.loads(events[1])
    assert first["choices"][0]["delta"] == {"role": "assistant", "content": "Hello"}
    assert last["choices"][0]["finish_reason"] == "stop"
    assert completion("Hello")["choices"][0]["message"]["content"] == "Hello"


def test_a_whatsapp_token_alone_does_not_turn_whatsapp_on():
    def built(**values):
        settings = Settings(_env_file=None, whatsapp_access_token="t", **values)
        return build_whatsapp(settings)

    assert built(whatsapp_enabled=False, fake_whatsapp=False) is None
    assert isinstance(built(whatsapp_enabled=False, fake_whatsapp=True), FakeWhatsApp)
    assert isinstance(built(whatsapp_enabled=True, fake_whatsapp=True), WhatsAppCloud)


def test_whatsapp_signature():
    # HMAC-SHA256 of b"body" with key "secret".
    good = "sha256=dc46983557fea127b43af721467eb9b3fde2338fe3e14f51952aa8478c13d355"
    assert valid_signature("secret", b"body", good)
    assert not valid_signature("secret", b"body!", good)
    assert not valid_signature("secret", b"body", good.removeprefix("sha256="))


def test_a_reply_is_sent_to_the_cloud_api():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"messages": [{"id": "wamid.out"}]})

    client = WhatsAppCloud("token-for-test", 5, httpx.MockTransport(handler))
    asyncio.run(client.send_text("1234", {"to": "+919876543210"}, "x" * 5000))
    sent = json.loads(calls[0].content)
    assert str(calls[0].url) == "https://graph.facebook.com/v27.0/1234/messages"
    assert calls[0].headers["authorization"] == "Bearer token-for-test"
    assert sent["to"] == "+919876543210" and len(sent["text"]["body"]) == 4096


def test_a_refused_reply_raises():
    client = WhatsAppCloud("t", 5, httpx.MockTransport(lambda request: httpx.Response(401)))
    with pytest.raises(WhatsAppError, match="HTTP 401, Meta error None"):
        asyncio.run(client.send_text("1234", {"to": "+919876543210"}, "hello"))


def test_a_refused_reply_says_which_meta_error_it_was():
    refusal = {"error": {"code": 131005, "message": "Access denied"}}
    client = WhatsAppCloud(
        "t", 5, httpx.MockTransport(lambda request: httpx.Response(403, json=refusal))
    )
    with pytest.raises(WhatsAppError, match="HTTP 403, Meta error 131005"):
        asyncio.run(client.send_text("1234", {"to": "+919876543210"}, "hello"))
