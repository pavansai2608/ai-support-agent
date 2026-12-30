"""Asks Razorpay about unpaid links, because its webhook can fail to arrive.

The webhook and this check both end in `mark_paid`, so the same rules apply to both.
"""

import asyncio
import logging
from datetime import timedelta

from pydantic import BaseModel
from sqlalchemy import func, select, update

from backend.db.models import Booking
from backend.integrations.payments import FAKE_LINK, PaymentError
from backend.services import Services

logger = logging.getLogger(__name__)


class LinkState(BaseModel):
    """What Razorpay says about a payment link."""

    id: str
    amount_paid: int
    currency: str
    status: str


async def mark_paid(services: Services, link: LinkState) -> str:
    if link.status != "paid":
        return "ignored"
    async with services.sessions() as session:
        booking = await session.scalar(select(Booking).where(Booking.payment_link_id == link.id))
        if booking is None:
            logger.warning("payment for an unknown link")
            return "ignored"
        if link.currency != "INR" or link.amount_paid != booking.price_paise:
            logger.warning("payment amount does not match booking %s", booking.id)
            return "amount_mismatch"
        # Only an unpaid booking changes, so hearing of a payment twice does nothing.
        changed = await session.execute(
            update(Booking)
            .where(Booking.id == booking.id, Booking.payment_status == "unpaid")
            .values(payment_status="paid")
        )
        await session.commit()
    return "paid" if changed.rowcount else "already_paid"


async def check_unpaid(services: Services) -> int:
    """Looks up each recent unpaid link once. Returns how many bookings became paid."""
    window = timedelta(hours=services.settings.payment_check_hours)
    async with services.sessions() as session:
        link_ids = list(
            await session.scalars(
                select(Booking.payment_link_id)
                .where(
                    Booking.payment_status == "unpaid",
                    Booking.payment_link_id.is_not(None),
                    Booking.payment_link_id.not_like(f"{FAKE_LINK}%"),
                    Booking.created_at > func.now() - window,
                )
                .order_by(Booking.created_at.desc())
            )
        )
    paid = 0
    for link_id in link_ids:
        try:
            found = await services.payments.fetch_link(link_id)
        except PaymentError as error:
            # Razorpay is down or refusing us, so the other links would fail too.
            logger.warning("could not check payments: %s", error)
            break
        if found and await mark_paid(services, LinkState.model_validate(found)) == "paid":
            paid += 1
    if paid:
        logger.info("marked %d booking(s) paid after asking Razorpay", paid)
    return paid


async def keep_checking(services: Services) -> None:
    while True:
        await asyncio.sleep(services.settings.payment_check_seconds)
        try:
            await check_unpaid(services)
        except Exception as error:  # one failed round must not end the checks for good
            logger.warning("payment check failed (%s)", type(error).__name__)
