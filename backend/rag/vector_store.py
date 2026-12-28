"""Qdrant connection."""

from qdrant_client import AsyncQdrantClient

from backend.settings import Settings


def build_qdrant_client(settings: Settings) -> AsyncQdrantClient:
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        timeout=int(settings.dependency_timeout_seconds),
        check_compatibility=False,
    )


async def ping_qdrant(client: AsyncQdrantClient) -> None:
    await client.get_collections()
