"""Links a business to a WhatsApp number. Only the operator may do this.

    python -m backend.tenants.set_whatsapp --slug sunrise --phone-number-id ID

It is not part of the API on purpose: every number on the platform's Meta app delivers to the same
webhook, so a business choosing its own id could receive another business's customers.
"""

import argparse
import asyncio

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from backend.db.engine import build_engine
from backend.db.models import Tenant
from backend.db.session import build_session_factory
from backend.settings import get_settings


async def run(slug: str, phone_number_id: str | None) -> bool:
    engine = build_engine(get_settings())
    try:
        async with build_session_factory(engine)() as session:
            result = await session.execute(
                update(Tenant)
                .where(Tenant.slug == slug)
                .values(whatsapp_phone_number_id=phone_number_id)
            )
            await session.commit()
            return result.rowcount == 1
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Set or clear a business's WhatsApp number")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--phone-number-id", default="", help="leave out to unlink")
    args = parser.parse_args()
    try:
        found = asyncio.run(run(args.slug, args.phone_number_id[:40] or None))
    except IntegrityError:
        raise SystemExit("Another business already uses this number.") from None
    if not found:
        raise SystemExit("No business has this slug.")
    print("done")


if __name__ == "__main__":
    main()
