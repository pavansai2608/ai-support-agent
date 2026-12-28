"""Runs against the real Postgres and Qdrant containers."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.api.main import create_app
from backend.db.engine import build_engine
from backend.settings import get_settings

pytestmark = pytest.mark.integration


def test_health_reaches_postgres_and_qdrant():
    with TestClient(create_app(get_settings())) as client:
        response = client.get("/health")
    assert response.status_code == 200, response.text


@pytest.mark.anyio
async def test_migrations_reach_head(migrated):
    engine = build_engine(get_settings())
    async with engine.connect() as connection:
        version = await connection.scalar(text("SELECT version_num FROM alembic_version"))
    await engine.dispose()
    assert version == migrated
