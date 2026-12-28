"""Links a business to a Google Calendar. Only the operator may do this.

    python -m backend.tenants.set_calendar --slug sunrise --calendar-id ID

It is not part of the API on purpose: the service account can see every calendar shared with it,
so a business choosing its own id could reach another business's calendar.
"""

import argparse
import asyncio

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from backend.db.engine import build_engine
from backend.db.models import Tenant
from backend.db.session import build_session_factory
from backend.settings import get_settings


async def run(slug: str, calendar_id: str | None) -> bool:
    engine = build_engine(get_settings())
    try:
        async with build_session_factory(engine)() as session:
            result = await session.execute(
                update(Tenant).where(Tenant.slug == slug).values(calendar_id=calendar_id)
            )
            await session.commit()
            return result.rowcount == 1
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Set or clear a business's calendar")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--calendar-id", default="", help="leave out to unlink")
    args = parser.parse_args()
    try:
        found = asyncio.run(run(args.slug, args.calendar_id[:200] or None))
    except IntegrityError:
        raise SystemExit("Another business already uses this calendar.") from None
    if not found:
        raise SystemExit("No business has this slug.")
    print("done")


if __name__ == "__main__":
    main()
