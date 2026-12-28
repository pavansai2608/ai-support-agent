import pytest
from qdrant_client.http.exceptions import ResponseHandlingException
from sqlalchemy import select

from backend.api import documents
from backend.db.models import Message, Ticket
from backend.rag.documents import Page
from backend.tests.fakes import FakeChat

pytestmark = pytest.mark.integration


def ask(harness, headers, question):
    return harness.client.post("/v1/chat", json={"message": question}, headers=headers)


def test_pdf_is_imported_and_answers_cite_its_page(harness):
    clinic = harness.business("Sunrise Family Clinic")
    document = harness.upload(clinic, "synthetic_clinic.pdf")
    assert document["status"] == "ready" and document["chunk_count"] >= 3

    response = ask(harness, clinic.widget, "What is the dentist's consultation fee?")
    assert response.status_code == 200
    body = response.json()
    assert body["answered"] is True
    assert body["citations"][0]["source"] == "synthetic_clinic.pdf"
    assert body["citations"][0]["page"] in (1, 2, 3)


def test_web_page_is_imported_and_answers_cite_its_address(harness, monkeypatch):
    async def fake_read(address, max_bytes, timeout_seconds):
        return [Page("The shop is open from 10 AM to 9 PM.", url=address)]

    monkeypatch.setattr(documents, "read_web_page", fake_read)
    shop = harness.business("Lakshmi Silks")
    accepted = harness.client.post(
        "/v1/documents/url", json={"url": "https://example.com/hours"}, headers=shop.secret
    )
    assert accepted.status_code == 202
    body = ask(harness, shop.secret, "When do you open?").json()
    assert body["citations"][0]["url"] == "https://example.com/hours"


def test_one_business_cannot_read_anothers_documents(harness):
    clinic = harness.business("Sunrise Family Clinic")
    shop = harness.business("Lakshmi Silks")
    clinic_document = harness.upload(clinic, "synthetic_clinic.pdf")

    assert harness.client.get("/v1/documents", headers=shop.secret).json() == []
    other = harness.client.get(f"/v1/documents/{clinic_document['id']}", headers=shop.secret)
    assert other.status_code == 404

    # Nothing to search yet, so the model is not called at all.
    body = ask(harness, shop.secret, "What is the dentist's consultation fee?").json()
    assert (body["answered"], body["citations"]) == (False, [])
    assert body["reply"].startswith("I do not have that information.")
    assert body["ticket"]
    assert harness.chat.calls == []  # the answering model was never called

    harness.upload(shop, "synthetic_clothing_shop.pdf")
    body = ask(harness, shop.widget, "What is the dentist's consultation fee?").json()
    sent_to_model = str(harness.chat.calls)
    assert "Lakshmi" in sent_to_model and "Sunrise Family" not in sent_to_model
    assert all(c["source"] == "synthetic_clothing_shop.pdf" for c in body["citations"])


@pytest.mark.parametrize(
    ("question", "source", "page"),
    [
        ("How much is a paediatrician consultation?", "synthetic_clinic.pdf", 2),
        ("बच्चों के डॉक्टर की फीस कितनी है?", "synthetic_clinic.pdf", 2),
        ("పిల్లల డాక్టర్ ఫీజు ఎంత?", "synthetic_clinic.pdf", 2),
        ("क्लिनिक रविवार को कब खुलता है?", "synthetic_clinic.pdf", 1),
        ("ఆదివారం క్లినిక్ ఎప్పుడు తెరిచి ఉంటుంది?", "synthetic_clinic.pdf", 1),
        ("अपॉइंटमेंट कैसे रद्द करें?", "synthetic_clinic.pdf", 3),
        ("అపాయింట్‌మెంట్ రద్దు చేయాలంటే ఎలా?", "synthetic_clinic.pdf", 3),
        ("क्या आप चीज़ें वापस लेते हैं?", "synthetic_clothing_shop.pdf", 3),
        ("హోమ్ డెలివరీకి ఎంత సమయం పడుతుంది?", "synthetic_clothing_shop.pdf", 2),
    ],
)
def test_telugu_and_hindi_questions_find_the_english_page(harness, question, source, page):
    business = harness.business("Both documents")
    harness.upload(business, "synthetic_clinic.pdf")
    harness.upload(business, "synthetic_clothing_shop.pdf")

    async def search():
        embedding = await harness.services.embedder.aget_query_embedding(question)
        return await harness.services.vectors.search(business.id, embedding, 4)

    hits = harness.run(search)
    found = [(hit.source, hit.page) for hit in hits]
    assert (source, page) in found


def test_widget_key_can_only_chat_and_unknown_keys_are_refused(harness):
    clinic = harness.business("Sunrise Family Clinic")
    assert harness.client.get("/v1/documents", headers=clinic.widget).status_code == 403
    add = harness.client.post(
        "/v1/documents/url", json={"url": "https://example.com"}, headers=clinic.widget
    )
    assert add.status_code == 403
    for headers in ({}, {"Authorization": "Bearer sk_wrong"}, {"Authorization": "Bearer pk_x"}):
        assert ask(harness, headers, "hello").status_code == 401


def test_uploads_are_checked(harness):
    clinic = harness.business("Sunrise Family Clinic")

    def upload(content, kind="application/pdf"):
        files = {"file": ("x.pdf", content, kind)}
        return harness.client.post("/v1/documents/pdf", files=files, headers=clinic.secret)

    assert upload(b"MZ not a pdf").status_code == 415
    assert upload(b"%PDF-1.4", kind="text/html").status_code == 415
    limit = harness.services.settings.max_upload_mb * 1024 * 1024
    assert upload(b"%PDF-" + b"0" * limit).status_code == 413
    assert upload(b"%PDF-" + b"0" * (limit + 2 * 1024 * 1024)).status_code == 413
    broken = upload(b"%PDF-1.4 broken")
    stored = harness.client.get(f"/v1/documents/{broken.json()['id']}", headers=clinic.secret)
    assert stored.json()["status"] == "failed"
    assert "could not be read" in stored.json()["error"]


def test_invalid_messages_and_busy_model(harness):
    clinic = harness.business("Sunrise Family Clinic")
    assert ask(harness, clinic.widget, "   ").status_code == 422
    assert ask(harness, clinic.widget, "x" * 1001).status_code == 422
    harness.upload(clinic, "synthetic_clinic.pdf")
    harness.use_chat(FakeChat(TimeoutError()))
    body = ask(harness, clinic.widget, "When are you open?").json()
    assert body["route"] == "handoff" and body["ticket"]


def test_requests_are_rate_limited(harness):
    clinic = harness.business("Sunrise Family Clinic")
    harness.client.app.state.limiter.per_minute = 2
    codes = [ask(harness, clinic.widget, "hello").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_unreachable_search_database_hands_over_to_a_person(harness, monkeypatch):
    async def unreachable(*args):
        raise ResponseHandlingException(ConnectionError("refused"))

    clinic = harness.business("Sunrise Family Clinic")
    monkeypatch.setattr(harness.services.vectors, "search", unreachable)
    body = ask(harness, clinic.widget, "When are you open?").json()
    assert body["route"] == "handoff" and body["ticket"]


def route(name, language="en"):
    return FakeChat(f'{{"route": "{name}", "language": "{language}", "english_query": "Help"}}')


def rows(harness, model, tenant_id):
    async def load():
        async with harness.services.sessions() as session:
            found = await session.scalars(
                select(model).where(model.tenant_id == tenant_id).order_by(model.created_at)
            )
            return list(found)

    return harness.run(load)


def test_handoff_creates_one_ticket_and_saves_the_conversation(harness):
    clinic = harness.business("Sunrise Family Clinic")
    harness.use_router(route("handoff"))
    first = ask(harness, clinic.widget, "I want to talk to someone").json()
    second = harness.client.post(
        "/v1/chat",
        json={"message": "hello?", "conversation_id": first["conversation_id"]},
        headers=clinic.widget,
    ).json()

    assert first["ticket"] and first["ticket"] == second["ticket"]
    tickets = rows(harness, Ticket, clinic.id)
    assert [(t.status, t.summary) for t in tickets] == [("open", "Help")]
    messages = rows(harness, Message, clinic.id)
    assert [m.role for m in messages] == ["user", "assistant", "user", "assistant"]
    assert messages[1].latency_ms is not None
    # The second routing call saw the first exchange.
    assert "I want to talk to someone" in str(harness.router.calls[-1])


def test_greeting_needs_no_search_or_second_model_call(harness):
    clinic = harness.business("Sunrise Family Clinic")
    harness.use_router(route("greeting", "hi"))
    body = ask(harness, clinic.widget, "नमस्ते").json()
    assert body["language"] == "hi" and body["reply"].startswith("नमस्ते")
    assert harness.chat.calls == [] and body["ticket"] is None


def test_one_business_cannot_continue_anothers_conversation(harness):
    clinic = harness.business("Sunrise Family Clinic")
    shop = harness.business("Lakshmi Silks")
    conversation = ask(harness, clinic.widget, "hello").json()["conversation_id"]
    response = harness.client.post(
        "/v1/chat",
        json={"message": "what did they say?", "conversation_id": conversation},
        headers=shop.widget,
    )
    assert response.status_code == 404
    assert rows(harness, Message, shop.id) == []
    assert rows(harness, Ticket, shop.id) == []


@pytest.mark.parametrize(("language", "text"), [("hi", "kya haal hai"), ("te", "namaskaram andi")])
def test_languages_typed_in_english_letters_are_saved(harness, language, text):
    clinic = harness.business("Sunrise Family Clinic")
    harness.use_router(route("greeting", language))
    response = ask(harness, clinic.widget, text)
    assert response.status_code == 200
    assert response.json()["language"] == f"{language}-latin"
    assert {m.language for m in rows(harness, Message, clinic.id)} == {f"{language}-latin"}


def test_widget_key_cannot_continue_a_server_conversation(harness):
    clinic = harness.business("Sunrise Family Clinic")
    conversation = ask(harness, clinic.secret, "hello").json()["conversation_id"]
    body = {"message": "what did we discuss?", "conversation_id": conversation}
    assert harness.client.post("/v1/chat", json=body, headers=clinic.widget).status_code == 404
    assert harness.client.post("/v1/chat", json=body, headers=clinic.secret).status_code == 200


def test_a_removed_document_is_no_longer_searched(harness):
    clinic = harness.business("Sunrise Family Clinic")
    other = harness.business("Lakshmi Silks")
    document = harness.upload(clinic, "synthetic_clinic.pdf")["id"]
    path = f"/v1/documents/{document}"

    def passages():
        embedding = harness.client.portal.call(
            harness.services.embedder.aget_query_embedding, "When are you open?"
        )
        return harness.client.portal.call(harness.services.vectors.search, clinic.id, embedding, 5)

    assert passages()
    assert harness.client.delete(path, headers=other.secret).status_code == 404
    assert harness.client.delete(path, headers=clinic.widget).status_code == 403
    assert passages()
    assert harness.client.delete(path, headers=clinic.secret).status_code == 204
    assert not passages()
    assert harness.client.get(path, headers=clinic.secret).status_code == 404
