"""Creating and looking up businesses."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import StaffUser, Tenant
from backend.tenants.security import hash_api_key, hash_password, new_api_key, new_widget_key


@dataclass
class NewTenant:
    tenant: Tenant
    api_key: str  # shown once; only its hash is stored


async def create_tenant(
    session: AsyncSession, name: str, slug: str, email: str, password: str
) -> NewTenant:
    api_key = new_api_key()
    tenant = Tenant(
        name=name, slug=slug, api_key_hash=hash_api_key(api_key), widget_key=new_widget_key()
    )
    session.add(tenant)
    await session.flush()
    session.add(
        StaffUser(tenant_id=tenant.id, email=email.lower(), password_hash=hash_password(password))
    )
    await session.commit()
    return NewTenant(tenant, api_key)


async def find_by_api_key(session: AsyncSession, api_key: str) -> Tenant | None:
    return await session.scalar(select(Tenant).where(Tenant.api_key_hash == hash_api_key(api_key)))


async def find_by_widget_key(session: AsyncSession, widget_key: str) -> Tenant | None:
    return await session.scalar(select(Tenant).where(Tenant.widget_key == widget_key))
