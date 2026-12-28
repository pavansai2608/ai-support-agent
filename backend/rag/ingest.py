"""Turns a PDF or web page into searchable chunks, recording progress on the document row."""

import asyncio
import logging
import uuid
from collections.abc import Awaitable, Callable

from llama_index.core.schema import MetadataMode
from sqlalchemy import update

from backend.db.models import Document
from backend.rag.chunking import split_pages
from backend.rag.documents import Page
from backend.rag.errors import IngestError
from backend.services import Services

logger = logging.getLogger(__name__)

PageLoader = Callable[[], Awaitable[list[Page]]]


async def set_status(
    services: Services,
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    status: str,
    error: str | None = None,
    chunk_count: int = 0,
) -> None:
    async with services.sessions() as session:
        await session.execute(
            update(Document)
            .where(Document.id == document_id, Document.tenant_id == tenant_id)
            .values(status=status, error=error, chunk_count=chunk_count)
        )
        await session.commit()


async def ingest_document(
    services: Services,
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    source: str,
    load_pages: PageLoader,
) -> None:
    try:
        pages = await load_pages()
        nodes = await asyncio.to_thread(
            split_pages, pages, tenant_id, document_id, source, services.tokenize
        )
        texts = [node.get_content(metadata_mode=MetadataMode.EMBED) for node in nodes]
        embeddings = await services.embedder.aget_text_embedding_batch(texts)
        for node, embedding in zip(nodes, embeddings, strict=True):
            node.embedding = embedding
        await services.vectors.add(tenant_id, nodes)
    except IngestError as error:
        await set_status(services, tenant_id, document_id, "failed", error=str(error))
    except Exception:  # runs in the background: the failure must reach the document row
        logger.exception("ingestion failed for document %s", document_id)
        await set_status(
            services, tenant_id, document_id, "failed", error="The document could not be processed."
        )
    else:
        await set_status(services, tenant_id, document_id, "ready", chunk_count=len(nodes))
