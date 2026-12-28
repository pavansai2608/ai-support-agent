"""Splits pages into chunks small enough for the embedding model (512 tokens at most)."""

import uuid
from collections.abc import Callable

from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import NodeRelationship, RelatedNodeInfo, TextNode

from backend.rag.documents import Page

CHUNK_TOKENS = 320
CHUNK_OVERLAP_TOKENS = 40


def split_pages(
    pages: list[Page],
    tenant_id: uuid.UUID,
    document_id: uuid.UUID,
    source: str,
    tokenize: Callable[[str], list],
) -> list[TextNode]:
    splitter = SentenceSplitter(
        chunk_size=CHUNK_TOKENS, chunk_overlap=CHUNK_OVERLAP_TOKENS, tokenizer=tokenize
    )
    nodes = []
    for page in pages:
        for chunk in splitter.split_text(page.text):
            metadata = {
                "tenant_id": str(tenant_id),
                "document_id": str(document_id),
                "source": source,
                "page": page.number,
                "url": page.url,
            }
            nodes.append(
                TextNode(
                    text=chunk,
                    metadata=metadata,
                    # Only the text itself is embedded.
                    excluded_embed_metadata_keys=list(metadata),
                    excluded_llm_metadata_keys=list(metadata),
                    # The vector store files a chunk under this id; without it the id is lost
                    # and a document's chunks cannot be removed.
                    relationships={
                        NodeRelationship.SOURCE: RelatedNodeInfo(node_id=str(document_id))
                    },
                )
            )
    return nodes
