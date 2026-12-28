import uuid

import pytest
from pydantic import SecretStr

from backend.db.models import LLMCall
from backend.llm.client import LLMClient, LLMUnavailable, parse_json_object, response_text
from backend.llm.providers import build_providers
from backend.tests.fakes import FakeChat, MemorySessions, provider
from backend.tests.unit.test_health import make_settings

TENANT = uuid.uuid4()
MESSAGES = [("human", "hi")]


def calls(sessions: MemorySessions) -> list[LLMCall]:
    return [row for row in sessions.added if isinstance(row, LLMCall)]


@pytest.mark.anyio
async def test_falls_back_when_the_first_provider_fails():
    sessions = MemorySessions()
    groq = FakeChat(ConnectionError("down"))
    gemini = FakeChat('{"ok": true}')
    client = LLMClient([provider("groq", groq), provider("gemini", gemini)], sessions, 5)

    assert await client.complete_json(TENANT, "answer", MESSAGES) == {"ok": True}
    assert [(c.provider, c.error) for c in calls(sessions)] == [
        ("groq", "ConnectionError"),
        ("gemini", None),
    ]


@pytest.mark.anyio
async def test_unreadable_reply_also_falls_back():
    client = LLMClient(
        [provider("groq", FakeChat("sorry")), provider("gemini", FakeChat('{"ok": 1}'))],
        MemorySessions(),
        5,
    )
    assert await client.complete_json(TENANT, "answer", MESSAGES) == {"ok": 1}


@pytest.mark.anyio
async def test_raises_when_every_provider_fails():
    client = LLMClient([provider("groq", FakeChat(TimeoutError()))], MemorySessions(), 5)
    with pytest.raises(LLMUnavailable):
        await client.complete_json(TENANT, "answer", MESSAGES)


@pytest.mark.anyio
async def test_same_question_is_cached_per_tenant_and_cost_is_recorded():
    sessions = MemorySessions()
    chat = FakeChat('{"ok": true}')
    client = LLMClient([provider("groq", chat)], sessions, 5)

    await client.complete_json(TENANT, "answer", MESSAGES)
    await client.complete_json(TENANT, "answer", MESSAGES)
    assert len(chat.calls) == 1
    first, second = calls(sessions)
    assert first.cost_usd == pytest.approx((1000 * 0.33 + 100 * 0.71) / 1_000_000)
    assert second.cached and second.cost_usd == 0

    await client.complete_json(uuid.uuid4(), "answer", MESSAGES)
    assert len(chat.calls) == 2


def test_response_text_handles_content_blocks():
    blocks = [{"type": "thinking", "thinking": "x"}, {"type": "text", "text": '{"a": 1}'}]
    assert parse_json_object(response_text(blocks)) == {"a": 1}
    assert parse_json_object('```json\n{"a": 2}\n```') == {"a": 2}
    with pytest.raises(ValueError):
        parse_json_object("no json here")


def test_backup_models_are_tried_after_the_main_ones():
    keys = {"groq_api_key": SecretStr("gsk_x"), "gemini_api_key": SecretStr("x")}
    settings = make_settings(**keys)
    assert [p.model for p in build_providers(settings)] == [
        "openai/gpt-oss-120b",
        "gemini-3.5-flash-lite",
        "qwen/qwen3.8-27b",
        "gemini-3.1-flash-lite",
    ]
    router = build_providers(settings, settings.groq_router_model)
    assert [p.model for p in router][0] == "openai/gpt-oss-20b"
    off = settings.model_copy(update={"gemini_backup_model": "", "groq_backup_model": ""})
    assert [p.name for p in build_providers(off)] == ["groq", "gemini"]
