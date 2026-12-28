"""The shared objects the API and agents work with."""

from collections.abc import Callable
from dataclasses import dataclass

from llama_index.core.base.embeddings.base import BaseEmbedding

from backend.db.session import SessionFactory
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
