"""Sets a new password for a member of staff and signs them out everywhere.

    python -m backend.tenants.set_password --email owner@example.com

The password is read from STAFF_PASSWORD, or generated and printed once. There is no page for
this on purpose: resetting needs proof of who is asking, and nothing here can send email.
"""

import argparse
import asyncio
import os
import secrets

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import delete, select

from backend.db.engine import build_engine
from backend.db.models import StaffSession, StaffUser
from backend.db.session import build_session_factory
from backend.settings import get_settings
from backend.tenants.security import hash_password


class NewPassword(BaseModel):
    password: str = Field(min_length=12, max_length=200)


async def run(email: str, password: str) -> bool:
    engine = build_engine(get_settings())
    try:
        async with build_session_factory(engine)() as session:
            user = await session.scalar(select(StaffUser).where(StaffUser.email == email.lower()))
            if user is None:
                return False
            user.password_hash = hash_password(password)
            await session.execute(delete(StaffSession).where(StaffSession.staff_user_id == user.id))
            await session.commit()
            return True
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Set a new password for a member of staff")
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    generated = not os.environ.get("STAFF_PASSWORD")
    password = os.environ.get("STAFF_PASSWORD") or secrets.token_urlsafe(16)
    try:
        NewPassword(password=password)
    except ValidationError:
        raise SystemExit("The password must be 12 to 200 characters.") from None
    if not asyncio.run(run(args.email, password)):
        raise SystemExit("No member of staff has this address.")
    print(f"password: {password}" if generated else "done")


if __name__ == "__main__":
    main()
