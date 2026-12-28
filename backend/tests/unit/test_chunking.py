import uuid

from backend.rag.chunking import CHUNK_TOKENS, split_pages
from backend.rag.documents import Page


def test_long_pages_are_split_and_keep_their_page_number_and_owner():
    text = " ".join(f"Sentence number {i} is here." for i in range(400))
    tenant, document = uuid.uuid4(), uuid.uuid4()
    nodes = split_pages([Page(text, number=4)], tenant, document, "a.pdf", str.split)

    assert len(nodes) > 1
    assert all(len(node.text.split()) <= CHUNK_TOKENS for node in nodes)
    assert {node.metadata["page"] for node in nodes} == {4}
    assert {node.metadata["tenant_id"] for node in nodes} == {str(tenant)}
