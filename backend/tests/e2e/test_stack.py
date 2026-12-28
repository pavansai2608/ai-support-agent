"""Runs against the whole compose stack: docker compose -f infra/docker-compose.yml up."""

import os

import httpx
import pytest
from dotenv import load_dotenv

pytestmark = pytest.mark.e2e

load_dotenv()


def test_api_is_healthy():
    response = httpx.get(f"{os.environ['E2E_API_URL']}/health", timeout=10)
    assert response.json() == {
        "status": "ok",
        "dependencies": {"postgres": "ok", "qdrant": "ok"},
    }


def test_frontend_serves_the_home_page():
    response = httpx.get(os.environ["E2E_FRONTEND_URL"], timeout=10)
    assert response.status_code == 200
    assert "Support agent" in response.text
