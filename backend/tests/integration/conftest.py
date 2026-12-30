"""A running app on the real Postgres, Qdrant and embedding model, with a fake LLM."""

import uuid
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import delete

from backend.api.main import create_app
from backend.db.models import Tenant
from backend.llm.client import LLMClient
from backend.rag.embeddings import E5Embedding
from backend.settings import get_settings
from backend.tenants.service import create_tenant
from backend.tests.fakes import FakeChat, provider

DOCUMENTS = Path("evals/documents")
REPLY = '{"answerable": true, "answer": "Here it is.", "citations": [1]}'
ROUTE_FAQ = '{"route": "faq", "language": "en", "english_query": ""}'


PASSWORD = "a-long-test-password"


@dataclass
class Business:
    id: uuid.UUID
    secret: dict[str, str]  # request headers
    widget: dict[str, str]
    email: str  # of the first member of staff, whose password is PASSWORD


class Harness:
    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.services = client.app.state.services
        self.created: list[uuid.UUID] = []
        self.chat = FakeChat(REPLY)
        self.use_chat(self.chat)
        self.use_router(FakeChat(ROUTE_FAQ))

    def use_chat(self, chat: FakeChat) -> None:
        self.chat = chat
        self.services.llm = LLMClient([provider("groq", chat)], self.services.sessions, 5)

    def use_router(self, chat: FakeChat) -> None:
        self.router = chat
        self.services.router_llm = LLMClient(
            [provider("groq", chat, "openai/gpt-oss-20b")], self.services.sessions, 5
        )

    def run(self, function, *args):
        return self.client.portal.call(function, *args)

    def business(self, name: str) -> Business:
        slug = f"test-{uuid.uuid4().hex[:12]}"

        async def create():
            async with self.services.sessions() as session:
                return await create_tenant(session, name, slug, f"{slug}@example.com", PASSWORD)

        created = self.run(create)
        self.created.append(created.tenant.id)
        return Business(
            created.tenant.id,
            {"Authorization": f"Bearer {created.api_key}"},
            {"Authorization": f"Bearer {created.tenant.widget_key}"},
            f"{slug}@example.com",
        )

    def upload(self, business: Business, name: str) -> dict:
        """The import runs before the test client returns, so the document is finished."""
        files = {"file": (name, (DOCUMENTS / name).read_bytes(), "application/pdf")}
        accepted = self.client.post("/v1/documents/pdf", files=files, headers=business.secret)
        assert accepted.status_code == 202, accepted.text
        url = f"/v1/documents/{accepted.json()['id']}"
        return self.client.get(url, headers=business.secret).json()

    def cleanup(self) -> None:
        async def remove():
            for tenant_id in self.created:
                await self.services.vectors.delete_tenant(tenant_id)
            async with self.services.sessions() as session:
                await session.execute(delete(Tenant).where(Tenant.id.in_(self.created)))
                await session.commit()

        self.run(remove)


@pytest.fixture(scope="session", autouse=True)
def migrated() -> str:
    """Every integration test starts from a migrated database, whatever order they run in."""
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    return ScriptDirectory.from_config(config).get_current_head()


@pytest.fixture(scope="session")
def embedder():
    """One copy of the model for the whole run. A copy per app used gigabytes of memory."""
    return E5Embedding(get_settings().embedding_model_dir)


@pytest.fixture
def harness(embedder):
    # Keys in .env must not make tests upload traces or ask Razorpay about real links.
    settings = get_settings().model_copy(
        update={
            "qdrant_collection": "test_documents",
            "rate_limit_per_minute": 1000,
            "langsmith_api_key": SecretStr(""),
            "payment_check_seconds": 0,
        }
    )
    with TestClient(create_app(settings)) as client:
        client.app.state.services.embedder = embedder
        value = Harness(client)
        try:
            yield value
        finally:
            value.cleanup()
