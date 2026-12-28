"""Creates a business and its first staff user.

    python -m backend.tenants.create --name "Sunrise Clinic" --slug sunrise --email a@example.com

The password is read from STAFF_PASSWORD, or generated. Keys and passwords are printed once.
"""

import argparse
import asyncio
import json
import os
import secrets

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from backend.db.engine import build_engine
from backend.db.session import build_session_factory
from backend.settings import get_settings
from backend.tenants.service import create_tenant


class TenantInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,58}$")
    email: EmailStr
    password: str = Field(min_length=12, max_length=200)


async def run(data: TenantInput) -> dict[str, str]:
    engine = build_engine(get_settings())
    try:
        async with build_session_factory(engine)() as session:
            created = await create_tenant(session, data.name, data.slug, data.email, data.password)
    finally:
        await engine.dispose()
    return {
        "tenant_id": str(created.tenant.id),
        "api_key": created.api_key,
        "widget_key": created.tenant.widget_key,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a business")
    parser.add_argument("--name", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    generated = not os.environ.get("STAFF_PASSWORD")
    password = os.environ.get("STAFF_PASSWORD") or secrets.token_urlsafe(16)
    data = TenantInput(name=args.name, slug=args.slug, email=args.email, password=password)
    try:
        result = asyncio.run(run(data))
    except IntegrityError:
        raise SystemExit("A business with this slug or email already exists.") from None
    if generated:
        result["password"] = password
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
