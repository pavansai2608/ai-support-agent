FROM ghcr.io/astral-sh/uv:0.12.0 AS uv

FROM python:3.11-slim AS build
COPY --from=uv /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# The embedding model gets its own stage, so a code change does not download it again.
# models_cache/ is copied first: when it already holds the model, nothing is downloaded.
FROM build AS model
COPY backend/__init__.py ./backend/
COPY backend/rag/__init__.py backend/rag/model_files.py ./backend/rag/
COPY models_cache ./models_cache
RUN .venv/bin/python -m backend.rag.model_files models_cache/e5-small

FROM python:3.11-slim
WORKDIR /app
RUN useradd --system --uid 10001 app
COPY --from=build /app/.venv /app/.venv
COPY --from=model /app/models_cache/e5-small /app/models/e5-small
COPY alembic.ini ./
COPY backend ./backend
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 EMBEDDING_MODEL_DIR=/app/models/e5-small
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn --factory backend.api.main:create_app --host 0.0.0.0 --port 8000"]
