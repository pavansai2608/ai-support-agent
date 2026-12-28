"""Signing staff in and out."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import StaffSession, StaffUser, Tenant
from backend.tenants.security import (
    hash_api_key,
    hash_password,
    new_session_token,
    verify_password,
)

# Checked when the address is unknown, so that both failures take as long.
NOBODY = hash_password("no such member of staff")


async def sign_in(
    session: AsyncSession, email: str, password: str, hours: int
) -> tuple[str, Tenant] | None:
    user = await session.scalar(select(StaffUser).where(StaffUser.email == email.lower()))
    if not verify_password(user.password_hash if user else NOBODY, password) or user is None:
        return None
    token = new_session_token()
    now = datetime.now(UTC)
    await session.execute(delete(StaffSession).where(StaffSession.expires_at <= now))
    session.add(
        StaffSession(
            token_hash=hash_api_key(token),
            tenant_id=user.tenant_id,
            staff_user_id=user.id,
            expires_at=now + timedelta(hours=hours),
        )
    )
    tenant = await session.get(Tenant, user.tenant_id)
    await session.commit()
    return token, tenant


async def sign_out(session: AsyncSession, token: str) -> None:
    await session.execute(
        delete(StaffSession).where(StaffSession.token_hash == hash_api_key(token))
    )
    await session.commit()


async def find_by_session_token(session: AsyncSession, token: str) -> Tenant | None:
    return await session.scalar(
        select(Tenant)
        .join(StaffSession, StaffSession.tenant_id == Tenant.id)
        .where(
            StaffSession.token_hash == hash_api_key(token),
            StaffSession.expires_at > datetime.now(UTC),
        )
    )
