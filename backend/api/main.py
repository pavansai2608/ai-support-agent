"""FastAPI application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import update

from backend.api import chat, documents, health
from backend.api.rate_limit import RateLimiter
from backend.db.engine import build_engine, ping_database
from backend.db.models import Document
from backend.db.session import SessionFactory, build_session_factory
from backend.llm.client import LLMClient
from backend.llm.providers import build_providers
from backend.rag.embeddings import E5Embedding, load_tokenizer
from backend.rag.vector_store import TenantVectorStore, build_qdrant_client, ping_qdrant
from backend.services import Services
from backend.settings import Settings, get_settings

logger = logging.getLogger(__name__)


async def fail_interrupted_documents(sessions: SessionFactory) -> None:
    """Imports run inside this process, so a restart leaves them unfinished."""
    try:
        async with sessions() as session:
            await session.execute(
                update(Document)
                .where(Document.status == "processing")
                .values(status="failed", error="Interrupted by a restart. Please add it again.")
            )
            await session.commit()
    except Exception as error:  # the health endpoint reports the database being down
        logger.warning("could not check unfinished documents (%s)", type(error).__name__)


def build_services(settings: Settings, sessions: SessionFactory, qdrant) -> Services:
    tokenizers = {}

    def tokenize(text: str) -> list:
        if "e5" not in tokenizers:
            tokenizers["e5"] = load_tokenizer(settings.embedding_model_dir)
        return tokenizers["e5"].encode(text).ids

    providers = build_providers(settings)
    if not providers:
        logger.warning("no LLM API key is set, so questions cannot be answered")
    return Services(
        settings=settings,
        sessions=sessions,
        vectors=TenantVectorStore(qdrant, settings.qdrant_collection),
        embedder=E5Embedding(settings.embedding_model_dir),
        llm=LLMClient(providers, sessions, settings.llm_timeout_seconds),
        router_llm=LLMClient(
            build_providers(settings, settings.groq_router_model),
            sessions,
            settings.llm_timeout_seconds,
        ),
        tokenize=tokenize,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = build_engine(settings)
        qdrant = build_qdrant_client(settings)
        sessions = build_session_factory(engine)
        app.state.services = build_services(settings, sessions, qdrant)
        await fail_interrupted_documents(sessions)
        app.state.checks = {
            "postgres": partial(ping_database, engine),
            "qdrant": partial(ping_qdrant, qdrant),
        }
        try:
            yield
        finally:
            await qdrant.close()
            await engine.dispose()

    app = FastAPI(title="Multilingual support agent", lifespan=lifespan)
    app.state.settings = settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.state.limiter = RateLimiter(settings.rate_limit_per_minute)
    max_body = (settings.max_upload_mb + 1) * 1024 * 1024

    @app.middleware("http")
    async def limit_body_size(request: Request, call_next):
        length = request.headers.get("content-length", "0")
        # A body without a declared length could be any size, so it is refused.
        if "transfer-encoding" in request.headers:
            return Response("Content-Length is required", status_code=411)
        if not length.isdigit() or int(length) > max_body:
            return Response("Request body is too large", status_code=413)
        return await call_next(request)

    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    return app
