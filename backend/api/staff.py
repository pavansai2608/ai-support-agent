"""Staff sign-in for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from backend.api.deps import ServicesDep, StaffCaller, bearer, limit_by_address
from backend.tenants.sessions import sign_in, sign_out

router = APIRouter(prefix="/v1/staff", tags=["staff"])


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class LoginOut(BaseModel):
    token: str
    business: str
    expires_in: int  # seconds


class Me(BaseModel):
    business: str


@router.post("/login", response_model=LoginOut)
async def login(body: LoginIn, request: Request, services: ServicesDep) -> LoginOut:
    # Counted per address being tried, so that one account cannot be guessed at quickly. The
    # dashboard's web server makes these calls, so the caller's network address says little.
    if not request.app.state.limiter.allow(f"login:{body.email.lower()}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts, wait a minute")
    hours = services.settings.staff_session_hours
    async with services.sessions() as session:
        signed_in = await sign_in(session, body.email, body.password, hours)
    if signed_in is None:
        limit_by_address(request, "bad-login")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    token, tenant = signed_in
    return LoginOut(token=token, business=tenant.name, expires_in=hours * 3600)


@router.get("/me", response_model=Me)
async def me(caller: StaffCaller) -> Me:
    return Me(business=caller.tenant.name)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    caller: StaffCaller,
    services: ServicesDep,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
) -> None:
    async with services.sessions() as session:
        await sign_out(session, credentials.credentials)
