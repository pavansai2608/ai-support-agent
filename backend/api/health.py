"""Health endpoint: reports whether the services we depend on are reachable."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()

Check = Callable[[], Awaitable[None]]


class Health(BaseModel):
    status: str
    dependencies: dict[str, str]


async def run_check(name: str, check: Check, limit_seconds: float) -> str:
    try:
        await asyncio.wait_for(check(), limit_seconds)
    except Exception as error:  # any failure means this dependency is down
        # Only the error type is logged: messages can contain connection details.
        logger.warning("health check failed: %s (%s)", name, type(error).__name__)
        return "down"
    return "ok"


@router.get("/health", response_model=Health)
async def health(request: Request, response: Response) -> Health:
    checks: dict[str, Check] = request.app.state.checks
    timeout: float = request.app.state.settings.dependency_timeout_seconds
    results = await asyncio.gather(
        *(run_check(name, check, timeout) for name, check in checks.items())
    )
    dependencies = dict(zip(checks, results, strict=True))
    healthy = all(result == "ok" for result in results)
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(status="ok" if healthy else "degraded", dependencies=dependencies)
