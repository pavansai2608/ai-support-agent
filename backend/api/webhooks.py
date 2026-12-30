"""Messages from Razorpay. No API key: the signature over the body proves who sent it."""

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ValidationError

from backend.api.deps import ServicesDep, limit_by_address
from backend.integrations.payment_check import LinkState, mark_paid
from backend.integrations.payments import valid_signature

router = APIRouter(prefix="/v1/webhooks", tags=["webhooks"])


class LinkWrapper(BaseModel):
    entity: LinkState


class Payload(BaseModel):
    payment_link: LinkWrapper


class Event(BaseModel):
    event: str
    payload: Payload


@router.post("/razorpay")
async def razorpay(request: Request, services: ServicesDep) -> dict[str, str]:
    limit_by_address(request, "webhook")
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
    if event.event != "payment_link.paid":
        return {"status": "ignored"}
    return {"status": await mark_paid(services, event.payload.payment_link.entity)}
