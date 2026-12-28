"""Who is calling, and may they do this."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.db.models import Tenant
from backend.services import Services
from backend.tenants.service import find_by_api_key, find_by_widget_key
from backend.tenants.sessions import find_by_session_token

bearer = HTTPBearer(auto_error=False)


@dataclass
class Caller:
    tenant: Tenant
    is_secret: bool  # False for the public widget key, which may only chat
    is_staff: bool = False  # signed in on the dashboard


def get_services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]


def limit_by_address(request: Request, purpose: str) -> None:
    """For calls that carry no valid key, so they can only be counted by where they come from."""
    client = request.client.host if request.client else "unknown"
    if not request.app.state.limiter.allow(f"{purpose}:{client}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests")


async def get_caller(
    request: Request,
    services: ServicesDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Caller:
    key = credentials.credentials if credentials else ""
    tenant = None
    is_staff = key.startswith("st_")
    is_secret = is_staff or key.startswith("sk_")
    if key.startswith(("sk_", "pk_", "st_")) and len(key) <= 100:
        find = find_by_widget_key
        if is_staff:
            find = find_by_session_token
        elif is_secret:
            find = find_by_api_key
        async with services.sessions() as session:
            tenant = await find(session, key)
    if tenant is None:
        limit_by_address(request, "bad-key")  # slows down guessing
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or unknown API key")
    return Caller(tenant, is_secret, is_staff)


def rate_limited(request: Request, caller: Annotated[Caller, Depends(get_caller)]) -> Caller:
    limiter = request.app.state.limiter
    kind = "staff" if caller.is_staff else caller.is_secret
    allowed = True
    if caller.is_secret:
        allowed = limiter.allow(f"{caller.tenant.id}:{kind}")
    else:
        # Every visitor of a website shares the widget key, so each is counted on their own, and
        # the business as a whole has a higher ceiling.
        visitor = request.client.host if request.client else "unknown"
        ceiling = request.app.state.settings.widget_rate_limit_per_minute
        allowed = limiter.allow(f"{caller.tenant.id}:widget:{visitor}") and limiter.allow(
            f"{caller.tenant.id}:widget", ceiling
        )
    if not allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests, try again soon")
    return caller


def require_secret_key(caller: Annotated[Caller, Depends(rate_limited)]) -> Caller:
    if not caller.is_secret:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This needs the secret API key")
    return caller


ChatCaller = Annotated[Caller, Depends(rate_limited)]
AdminCaller = Annotated[Caller, Depends(require_secret_key)]


def require_staff(caller: Annotated[Caller, Depends(rate_limited)]) -> Caller:
    if not caller.is_staff:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Sign in to see this")
    return caller


StaffCaller = Annotated[Caller, Depends(require_staff)]
