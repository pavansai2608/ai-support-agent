"""multilingual-e5-small, run locally with ONNX Runtime through FastEmbed.

The E5 models expect "query: " before questions and "passage: " before document text.
"""

import asyncio
import threading
from functools import lru_cache
from pathlib import Path

from fastembed import TextEmbedding
from fastembed.common.model_description import ModelSource, PoolingType
from llama_index.core.base.embeddings.base import BaseEmbedding
from pydantic import PrivateAttr
from tokenizers import Tokenizer

from backend.rag.model_files import EMBEDDING_DIMENSIONS, MODEL_FILE, MODEL_NAME


@lru_cache
def register_model() -> None:
    TextEmbedding.add_custom_model(
        model=MODEL_NAME,
        pooling=PoolingType.MEAN,
        normalization=True,
        sources=ModelSource(hf=MODEL_NAME),
        dim=EMBEDDING_DIMENSIONS,
        model_file=MODEL_FILE,
    )


def require_model(directory: str) -> Path:
    path = Path(directory)
    if not (path / MODEL_FILE).is_file():
        raise RuntimeError(
            f"Embedding model not found in {path}. "
            f"Run: uv run python -m backend.rag.model_files {path}"
        )
    return path


class E5Embedding(BaseEmbedding):
    """The model is loaded on first use, so starting the app stays fast."""

    _directory: str = PrivateAttr()
    _model: TextEmbedding | None = PrivateAttr(default=None)
    _lock: threading.Lock = PrivateAttr(default_factory=threading.Lock)

    def __init__(self, directory: str) -> None:
        super().__init__(model_name=MODEL_NAME)
        self._directory = directory

    def _load(self) -> TextEmbedding:
        with self._lock:
            if self._model is None:
                register_model()
                self._model = TextEmbedding(
                    MODEL_NAME,
                    specific_model_path=str(require_model(self._directory)),
                    providers=["CPUExecutionProvider"],
                )
        return self._model

    def _embed(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._load().embed(texts, batch_size=16)]

    def _get_query_embedding(self, query: str) -> list[float]:
        return self._embed([f"query: {query}"])[0]

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._embed([f"passage: {text}"])[0]

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return self._embed([f"passage: {text}" for text in texts])

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return await asyncio.to_thread(self._get_query_embedding, query)

    async def _aget_text_embedding(self, text: str) -> list[float]:
        return await asyncio.to_thread(self._get_text_embedding, text)

    async def _aget_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._get_text_embeddings, texts)


@lru_cache  # each copy takes about 300 MB, so one per process
def load_tokenizer(directory: str) -> Tokenizer:
    tokenizer = Tokenizer.from_file(str(require_model(directory) / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return tokenizer
