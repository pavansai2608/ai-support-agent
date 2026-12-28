"""The one place that calls a model: cache, timeout, fallback and cost logging.

Every call asks for JSON.
"""

import asyncio
import hashlib
import json
import logging
import time
import uuid
from contextvars import ContextVar

from sqlalchemy.exc import IntegrityError

from backend.db.models import LLMCache, LLMCall
from backend.db.session import SessionFactory
from backend.llm.pricing import cost_usd
from backend.llm.providers import Provider

logger = logging.getLogger(__name__)

# The conversation being answered, so that each call's cost can be counted against it.
current_conversation: ContextVar[uuid.UUID | None] = ContextVar(
    "current_conversation", default=None
)


class LLMUnavailable(Exception):
    """No provider returned a usable answer."""


def response_text(content: str | list) -> str:
    """Models return either a string or a list of content blocks."""
    if isinstance(content, str):
        return content
    parts = [
        block if isinstance(block, str) else block.get("text", "")
        for block in content
        if isinstance(block, str) or block.get("type") == "text"
    ]
    return "".join(parts)


def parse_json_object(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError("response holds no JSON object")
    return json.loads(text[start : end + 1])


class LLMClient:
    def __init__(
        self, providers: list[Provider], sessions: SessionFactory, timeout_seconds: float
    ) -> None:
        self.providers = providers
        self.sessions = sessions
        self.timeout_seconds = timeout_seconds

    async def complete_json(
        self, tenant_id: uuid.UUID, purpose: str, messages: list[tuple[str, str]]
    ) -> dict:
        for provider in self.providers:
            key = self._cache_key(tenant_id, provider, messages)
            cached = await self._read_cache(tenant_id, key)
            if cached is not None:
                await self._record(tenant_id, purpose, provider, cached=True)
                return json.loads(cached)
            started = time.perf_counter()
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    message = await provider.chat.ainvoke(messages)
                result = parse_json_object(response_text(message.content))
            except Exception as error:  # any provider failure moves on to the next one
                await self._record(
                    tenant_id, purpose, provider, started=started, error=type(error).__name__
                )
                continue
            usage = message.usage_metadata or {}
            await self._record(
                tenant_id,
                purpose,
                provider,
                started=started,
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            )
            await self._write_cache(tenant_id, key, json.dumps(result, ensure_ascii=False))
            return result
        raise LLMUnavailable("all providers failed")

    def _cache_key(
        self, tenant_id: uuid.UUID, provider: Provider, messages: list[tuple[str, str]]
    ) -> str:
        payload = json.dumps([str(tenant_id), provider.name, provider.model, messages])
        return hashlib.sha256(payload.encode()).hexdigest()

    async def _read_cache(self, tenant_id: uuid.UUID, key: str) -> str | None:
        async with self.sessions() as session:
            entry = await session.get(LLMCache, key)
        return entry.response if entry and entry.tenant_id == tenant_id else None

    async def _write_cache(self, tenant_id: uuid.UUID, key: str, response: str) -> None:
        async with self.sessions() as session:
            session.add(LLMCache(key=key, tenant_id=tenant_id, response=response))
            try:
                await session.commit()
            except IntegrityError:  # another request stored the same answer first
                await session.rollback()

    async def _record(
        self,
        tenant_id: uuid.UUID,
        purpose: str,
        provider: Provider,
        *,
        started: float | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cached: bool = False,
        error: str | None = None,
    ) -> None:
        latency_ms = int((time.perf_counter() - started) * 1000) if started else 0
        cost = cost_usd(provider.model, input_tokens, output_tokens)
        log = logger.warning if error else logger.info
        log(
            "llm call purpose=%s provider=%s model=%s latency_ms=%d input_tokens=%d "
            "output_tokens=%d cost_usd=%.6f cached=%s error=%s",
            purpose,
            provider.name,
            provider.model,
            latency_ms,
            input_tokens,
            output_tokens,
            cost,
            cached,
            error,
        )
        async with self.sessions() as session:
            session.add(
                LLMCall(
                    tenant_id=tenant_id,
                    purpose=purpose,
                    conversation_id=current_conversation.get(),
                    provider=provider.name,
                    model=provider.model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_usd=cost,
                    latency_ms=latency_ms,
                    cached=cached,
                    error=error,
                )
            )
            await session.commit()
