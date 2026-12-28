# Multilingual support agent

[![CI](https://github.com/pavansai2608/ai-support-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/pavansai2608/ai-support-agent/actions/workflows/ci.yml)

A customer support agent for Indian small businesses. A business uploads its documents or website,
and the agent answers customers in Telugu, Hindi or English, takes actions such as bookings, and
hands over to a person when it is unsure.

**Status:** setup only (phase 0 of 8). The services start and report their health. Document search,
the agents, the channels and the dashboard are not built yet. See [PLAN.md](PLAN.md).

## Architecture

The planned design. Only FastAPI, Postgres, Qdrant and a placeholder Next.js page exist today.

```mermaid
flowchart LR
  W[Web widget] --> API
  WA[WhatsApp] --> API
  V[Voice] --> API
  D[Admin dashboard] --> API
  API[FastAPI] --> G[Guardrails] --> S{Supervisor}
  S --> F[FAQ agent] --> Q[(Qdrant)]
  S --> B[Booking agent] --> C[Calendar and payments]
  S --> H[Handoff agent] --> P[(Postgres)]
```

## Run it

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 24 or newer.

```bash
cp .env.example .env
```

```bash
docker compose -f infra/docker-compose.yml up --build
```

The API health check is at <http://localhost:8010/health> and the web page at
<http://localhost:3000>. Ports can be changed in `.env`.

## Tests

The integration tests need Postgres and Qdrant running:

```bash
docker compose -f infra/docker-compose.yml up -d --wait postgres qdrant
```

```bash
uv sync
```

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
```

The end-to-end tests need the whole stack running:

```bash
uv run pytest -m e2e
```

Frontend checks, run inside `frontend/` after `npm ci`:

```bash
npm run lint && npm run build && npx tsc --noEmit
```

## Evaluation

Not built yet. No accuracy numbers are claimed until a real eval run exists.

## More

- [Design decisions](docs/DECISIONS.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md)
