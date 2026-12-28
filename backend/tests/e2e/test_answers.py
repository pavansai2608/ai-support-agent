"""Real documents, a real web page and the real models, through the running stack."""

import json
import os
import subprocess
import time
import uuid
from pathlib import Path

import httpx
import pytest
from dotenv import load_dotenv

from backend.tests.e2e.pacing import stay_under_model_rate_limits

load_dotenv()

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(
        not (os.environ.get("GROQ_API_KEY") and os.environ.get("GEMINI_API_KEY")),
        reason="SKIPPED, NOT PASSED: real-model tests need GROQ_API_KEY and GEMINI_API_KEY",
    ),
]

API = os.environ.get("E2E_API_URL", "")
WEB_PAGE = "https://en.wikipedia.org/wiki/Charminar"
DEVANAGARI = range(0x0900, 0x0980)
TELUGU = range(0x0C00, 0x0C80)


def in_backend(*command: str, env: dict[str, str] | None = None) -> str:
    flags = [item for name, value in (env or {}).items() for item in ("-e", f"{name}={value}")]
    result = subprocess.run(
        ["docker", "compose", "-f", "infra/docker-compose.yml", "exec", "-T", *flags, "backend"]
        + list(command),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout


def create_business(name: str) -> dict:
    slug = f"e2e-{uuid.uuid4().hex[:10]}"
    output = in_backend(
        "python", "-m", "backend.tenants.create",
        "--name", name, "--slug", slug, "--email", f"{slug}@example.com",
    )  # fmt: skip
    return json.loads(output) | {"slug": slug}


def wait_until_imported(headers: dict, document: dict) -> dict:
    deadline = time.monotonic() + 240
    while document["status"] == "processing" and time.monotonic() < deadline:
        time.sleep(2)
        document = httpx.get(f"{API}/v1/documents/{document['id']}", headers=headers).json()
    assert document["status"] == "ready", document
    return document


@pytest.fixture(scope="module")
def clinic() -> dict:
    business = create_business("Sunrise Family Clinic")
    headers = {"Authorization": f"Bearer {business['api_key']}"}
    pdf = Path("evals/documents/synthetic_clinic.pdf").read_bytes()
    uploaded = httpx.post(
        f"{API}/v1/documents/pdf",
        files={"file": ("synthetic_clinic.pdf", pdf, "application/pdf")},
        headers=headers,
    )
    page = httpx.post(f"{API}/v1/documents/url", json={"url": WEB_PAGE}, headers=headers)
    wait_until_imported(headers, uploaded.json())
    wait_until_imported(headers, page.json())
    return business | {"headers": headers}


def ask(headers: dict, question: str) -> dict:
    stay_under_model_rate_limits()
    response = httpx.post(f"{API}/v1/chat", json={"message": question}, headers=headers, timeout=90)
    assert response.status_code == 200, response.text
    body = response.json()
    print(f"\nQ: {question}\nA: {body['reply']!r} route={body['route']} ticket={body['ticket']}")
    for citation in body["citations"]:
        print(f"   [{citation['number']}] {citation['source']} page={citation['page']}")
    return body


def in_script(text: str, script: range) -> bool:
    return any(ord(character) in script for character in text)


@pytest.mark.parametrize(
    ("question", "script"),
    [
        ("How much is a paediatrician consultation?", None),
        ("बच्चों के डॉक्टर की फीस कितनी है?", DEVANAGARI),
        ("పిల్లల డాక్టర్ ఫీజు ఎంత?", TELUGU),
    ],
)
def test_pdf_answers_in_the_question_language_and_cite_the_page(clinic, question, script):
    body = ask(clinic["headers"], question)
    assert body["answered"] and body["route"] == "faq", body
    assert "500" in body["reply"]
    assert any(
        c["source"] == "synthetic_clinic.pdf" and c["page"] == 2 for c in body["citations"]
    ), body["citations"]
    if script:
        assert in_script(body["reply"], script)


@pytest.mark.parametrize(
    "question",
    [
        "In which year was the Charminar completed?",
        "चारमीनार किस साल बनकर तैयार हुआ था?",
        "చార్మినార్ ఏ సంవత్సరంలో నిర్మించబడింది?",
    ],
)
def test_web_page_answers_cite_its_address(clinic, question):
    body = ask(clinic["headers"], question)
    assert body["answered"] and body["route"] == "faq", body
    assert "1591" in body["reply"]
    assert any(c["url"] == WEB_PAGE for c in body["citations"]), body["citations"]


def test_question_outside_the_documents_is_not_answered(clinic):
    body = ask(clinic["headers"], "How much does an MRI scan cost here?")
    assert body["answered"] is False and body["citations"] == []


@pytest.mark.parametrize(
    ("message", "language", "script"),
    [
        ("I want to speak to a person about my bill.", "en", None),
        ("मुझे किसी इंसान से बात करनी है।", "hi", DEVANAGARI),
        ("నేను ఒక మనిషితో మాట్లాడాలి.", "te", TELUGU),
        ("mujhe kisi insaan se baat karni hai", "hi-latin", None),
        ("naaku mee staff tho matladali", "te-latin", None),
    ],
)
def test_asking_for_a_person_creates_a_ticket(clinic, message, language, script):
    body = ask(clinic["headers"], message)
    assert body["route"] == "handoff" and body["ticket"], body
    assert body["language"] == language
    assert body["ticket"] in body["reply"]
    if script:
        assert in_script(body["reply"], script)


@pytest.mark.parametrize(
    ("message", "language"),
    [
        ("pillala doctor fees entha?", "te-latin"),
        ("bachchon ke doctor ki fees kitni hai?", "hi-latin"),
    ],
)
def test_telugu_and_hindi_typed_in_english_letters(clinic, message, language):
    body = ask(clinic["headers"], message)
    assert body["language"] == language
    assert body["answered"] and "500" in body["reply"], body
    assert not in_script(body["reply"], TELUGU) and not in_script(body["reply"], DEVANAGARI)


def test_follow_up_question_uses_the_conversation(clinic):
    first = ask(clinic["headers"], "What is the dentist's consultation fee?")
    stay_under_model_rate_limits()
    response = httpx.post(
        f"{API}/v1/chat",
        json={"message": "and on which days?", "conversation_id": first["conversation_id"]},
        headers=clinic["headers"],
        timeout=90,
    )
    reply = response.json()["reply"]
    print(f"\nfollow-up: {reply!r}")
    assert "Tuesday" in reply and "Thursday" in reply


FALLBACK_SCRIPT = """
import asyncio, json, sys, uuid
from sqlalchemy import select
from backend.db.engine import build_engine
from backend.db.models import LLMCall
from backend.db.session import build_session_factory
from backend.llm.client import LLMClient
from backend.llm.providers import build_providers
from backend.settings import get_settings

async def main():
    settings, tenant = get_settings(), uuid.UUID(sys.argv[1])
    engine = build_engine(settings)
    sessions = build_session_factory(engine)
    client = LLMClient(build_providers(settings), sessions, settings.llm_timeout_seconds)
    reply = await client.complete_json(tenant, "fallback-check", [
        ("system", 'Reply with JSON only: {"ok": true}'), ("human", str(uuid.uuid4()))])
    async with sessions() as session:
        rows = await session.scalars(select(LLMCall).where(
            LLMCall.tenant_id == tenant, LLMCall.purpose == "fallback-check")
            .order_by(LLMCall.created_at))
        calls = [[row.provider, row.error] for row in rows]
    await engine.dispose()
    print(json.dumps({"reply": reply, "calls": calls}))

asyncio.run(main())
"""


def test_groq_failure_falls_back_to_gemini(clinic):
    output = in_backend(
        "python", "-c", FALLBACK_SCRIPT, clinic["tenant_id"],
        env={"GROQ_API_KEY": "invalid-key-to-force-failure"},
    )  # fmt: skip
    result = json.loads(output.strip().splitlines()[-1])
    print(f"\n{result}")
    # A second Gemini model follows the first, so there may be one more refused call between.
    first, *rest = result["calls"]
    assert first == ["groq", "AuthenticationError"]
    assert {provider for provider, _ in rest} == {"gemini"} and rest[-1][1] is None
