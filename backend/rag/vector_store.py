"""Qdrant storage. Every read and write names a tenant; there is no unfiltered search."""

import uuid
from dataclasses import dataclass

from llama_index.core.schema import TextNode
from llama_index.core.vector_stores.types import (
    MetadataFilter,
    MetadataFilters,
    VectorStoreQuery,
)
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import AsyncQdrantClient, models

from backend.rag.model_files import EMBEDDING_DIMENSIONS
from backend.settings import Settings


def build_qdrant_client(settings: Settings) -> AsyncQdrantClient:
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        timeout=settings.qdrant_timeout_seconds,
        check_compatibility=False,
    )


async def ping_qdrant(client: AsyncQdrantClient) -> None:
    await client.get_collections()


@dataclass
class Hit:
    text: str
    score: float
    document_id: str
    source: str
    page: int | None
    url: str | None


class TenantVectorStore:
    def __init__(self, client: AsyncQdrantClient, collection: str) -> None:
        self.client = client
        self.collection = collection
        self._ready = False

    async def ensure_collection(self) -> None:
        if self._ready:
            return
        if not await self.client.collection_exists(self.collection):
            await self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(
                    size=EMBEDDING_DIMENSIONS, distance=models.Distance.COSINE
                ),
            )
        await self.client.create_payload_index(
            self.collection,
            "tenant_id",
            models.KeywordIndexParams(type=models.KeywordIndexType.KEYWORD, is_tenant=True),
        )
        self._ready = True

    def _store(self) -> QdrantVectorStore:
        return QdrantVectorStore(collection_name=self.collection, aclient=self.client)

    async def add(self, tenant_id: uuid.UUID, nodes: list[TextNode]) -> None:
        if any(node.metadata.get("tenant_id") != str(tenant_id) for node in nodes):
            raise ValueError("every chunk must belong to the tenant it is stored for")
        await self.ensure_collection()
        await self._store().async_add(nodes)

    async def search(self, tenant_id: uuid.UUID, embedding: list[float], top_k: int) -> list[Hit]:
        await self.ensure_collection()
        query = VectorStoreQuery(
            query_embedding=embedding,
            similarity_top_k=top_k,
            filters=MetadataFilters(
                filters=[MetadataFilter(key="tenant_id", value=str(tenant_id))]
            ),
        )
        result = await self._store().aquery(query)
        return [
            Hit(
                text=node.get_content(),
                score=score,
                document_id=node.metadata["document_id"],
                source=node.metadata["source"],
                page=node.metadata.get("page"),
                url=node.metadata.get("url"),
            )
            for node, score in zip(result.nodes or [], result.similarities or [], strict=True)
        ]

    async def delete_tenant(self, tenant_id: uuid.UUID) -> None:
        await self.ensure_collection()
        await self.client.delete(
            self.collection,
            points_selector=models.Filter(
                must=[
                    models.FieldCondition(
                        key="tenant_id", match=models.MatchValue(value=str(tenant_id))
                    )
                ]
            ),
        )

    async def delete_document(self, tenant_id: uuid.UUID, document_id: uuid.UUID) -> None:
        await self.ensure_collection()
        wanted = {"tenant_id": str(tenant_id), "document_id": str(document_id)}
        await self.client.delete(
            self.collection,
            points_selector=models.Filter(
                must=[
                    models.FieldCondition(key=key, match=models.MatchValue(value=value))
                    for key, value in wanted.items()
                ]
            ),
        )
