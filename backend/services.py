"""The shared objects the API and agents work with."""

from collections.abc import Callable
from dataclasses import dataclass

from langsmith import Client as TraceClient
from llama_index.core.base.embeddings.base import BaseEmbedding

from backend.db.session import SessionFactory
from backend.integrations.calendar import GoogleCalendar
from backend.integrations.payments import FakePayments, Razorpay
from backend.integrations.whatsapp import FakeWhatsApp, WhatsAppCloud
from backend.llm.client import LLMClient
from backend.rag.vector_store import TenantVectorStore
from backend.settings import Settings


@dataclass
class Services:
    settings: Settings
    sessions: SessionFactory
    vectors: TenantVectorStore
    embedder: BaseEmbedding
    llm: LLMClient
    router_llm: LLMClient
    tokenize: Callable[[str], list]
    calendar: GoogleCalendar | None = None  # off until a service account file is set
    payments: Razorpay | FakePayments | None = None  # off until test keys are set
    whatsapp: WhatsAppCloud | FakeWhatsApp | None = None  # off until enabled, with a token
    tracer: TraceClient | None = None  # off until a LangSmith key is set
