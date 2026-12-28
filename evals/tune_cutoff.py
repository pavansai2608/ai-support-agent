"""Shows the best search score for each question in the dev set, to choose RETRIEVAL_MIN_SCORE.

    uv run python evals/tune_cutoff.py

The dev set exists only for choosing this cutoff. It is not the evaluation set.
"""

import json
import uuid
from pathlib import Path

from backend.rag.chunking import split_pages
from backend.rag.embeddings import E5Embedding, load_tokenizer
from backend.rag.pdf import read_pdf

HERE = Path(__file__).parent
MODEL_DIR = "models_cache/e5-small"


def main() -> None:
    tokenizer = load_tokenizer(MODEL_DIR)
    embedder = E5Embedding(MODEL_DIR)
    chunks = []
    for path in sorted((HERE / "documents").glob("*.pdf")):
        pages = read_pdf(path.read_bytes(), 50)
        nodes = split_pages(
            pages, uuid.uuid4(), uuid.uuid4(), path.name, lambda t: tokenizer.encode(t).ids
        )
        chunks += [node.text for node in nodes]
    vectors = embedder.get_text_embedding_batch(chunks)

    scores: dict[bool, list[float]] = {True: [], False: []}
    for line in (HERE / "dev_set.jsonl").read_text().splitlines():
        item = json.loads(line)
        query = embedder.get_query_embedding(item["question"])
        best = max(sum(a * b for a, b in zip(query, vector, strict=True)) for vector in vectors)
        scores[item["answerable"]].append(best)
        print(f"{best:.3f}  answerable={item['answerable']!s:5}  {item['question']}")
    print(f"\nlowest answerable:    {min(scores[True]):.3f}")
    print(f"highest unanswerable: {max(scores[False]):.3f}")


if __name__ == "__main__":
    main()
