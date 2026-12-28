"""Messages from Razorpay. No API key: the signature over the body proves who sent it."""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ValidationError
from sqlalchemy import select, update

from backend.api.deps import ServicesDep
from backend.db.models import Booking
from backend.integrations.payments import valid_signature

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])


class LinkEntity(BaseModel):
    id: str
    amount_paid: int
    currency: str
    status: str


class LinkWrapper(BaseModel):
    entity: LinkEntity


class Payload(BaseModel):
    payment_link: LinkWrapper


class Event(BaseModel):
    event: str
    payload: Payload


@router.post("/razorpay")
async def razorpay(request: Request, services: ServicesDep) -> dict[str, str]:
    client = request.client.host if request.client else "unknown"
    if not request.app.state.limiter.allow(f"webhook:{client}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests")
    secret = services.settings.razorpay_webhook_secret.get_secret_value()
    if not secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Payments are not set up")
    body = await request.body()
    if not valid_signature(secret, body, request.headers.get("x-razorpay-signature", "")):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad signature")

    # Other events have other shapes; they are accepted so Razorpay does not send them again.
    try:
        event = Event.model_validate_json(body)
    except ValidationError:
        return {"status": "ignored"}
    link = event.payload.payment_link.entity
    if event.event != "payment_link.paid" or link.status != "paid":
        return {"status": "ignored"}

    async with services.sessions() as session:
        booking = await session.scalar(select(Booking).where(Booking.payment_link_id == link.id))
        if booking is None:
            logger.warning("payment for an unknown link")
            return {"status": "ignored"}
        if link.currency != "INR" or link.amount_paid != booking.price_paise:
            logger.warning("payment amount does not match booking %s", booking.id)
            return {"status": "amount_mismatch"}
        # Only an unpaid booking changes, so a repeated event does nothing.
        changed = await session.execute(
            update(Booking)
            .where(Booking.id == booking.id, Booking.payment_status == "unpaid")
            .values(payment_status="paid")
        )
        await session.commit()
    return {"status": "paid" if changed.rowcount else "already_paid"}
