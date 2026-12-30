"""Meta's webhook. No API key: the signature over the body proves who sent it."""

import hmac
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.api.deps import ServicesDep, limit_by_address
from backend.channels.whatsapp import (
    DeliveryReport,
    IncomingMessage,
    Notification,
    answer,
)
from backend.db.models import ReceivedMessage, Tenant
from backend.integrations.whatsapp import valid_signature

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/webhooks/whatsapp", tags=["webhooks"])


@router.get("")
async def verify(request: Request, services: ServicesDep) -> Response:
    """Meta calls this once, when the webhook is added."""
    limit_by_address(request, "whatsapp-verify")
    expected = services.settings.whatsapp_verify_token.get_secret_value()
    query = request.query_params
    given = query.get("hub.verify_token", "")
    if (
        not expected
        or services.whatsapp is None
        or query.get("hub.mode") != "subscribe"
        or not hmac.compare_digest(expected.encode(), given.encode())
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verification failed")
    return Response(query.get("hub.challenge", "")[:200], media_type="text/plain")


async def take_in(services, tenant: Tenant, message: IncomingMessage) -> bool:
    """False when this message was already received."""
    async with services.sessions() as session:
        session.add(ReceivedMessage(id=message.id, tenant_id=tenant.id))
        try:
            await session.commit()
        except IntegrityError:
            return False
    return True


def log_failed_deliveries(reports: list[DeliveryReport]) -> None:
    """Meta can accept a reply and drop it later; this is the only place it says why."""
    for report in reports:
        if report.status == "failed":
            for error in report.errors:
                title = (error.title or "")[:200]
                logger.error("WhatsApp did not deliver a reply: error %s %s", error.code, title)


@router.post("")
async def receive(
    request: Request, services: ServicesDep, background: BackgroundTasks
) -> dict[str, str]:
    secret = services.settings.whatsapp_app_secret.get_secret_value()
    if not secret or services.whatsapp is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "WhatsApp is not set up")
    body = await request.body()
    if not valid_signature(secret, body, request.headers.get("x-hub-signature-256", "")):
        limit_by_address(request, "whatsapp-bad-signature")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad signature")
    try:
        notification = Notification.model_validate_json(body)
    except ValidationError:
        # Accepted all the same, or Meta would keep sending it for days.
        logger.warning("WhatsApp notification of an unknown shape")
        return {"status": "ignored"}

    for entry in notification.entry:
        for change in entry.changes:
            value = change.value
            log_failed_deliveries(value.statuses)
            if change.field != "messages" or not value.metadata or not value.messages:
                continue
            async with services.sessions() as session:
                tenant = await session.scalar(
                    select(Tenant).where(
                        Tenant.whatsapp_phone_number_id == value.metadata.phone_number_id
                    )
                )
            if tenant is None:
                logger.warning("WhatsApp message for a number no business uses")
                continue
            for message in value.messages:
                sender = message.sender or message.user_id
                if message.type == "reaction":  # a thumbs-up asks for nothing
                    continue
                if not sender or not await take_in(services, tenant, message):
                    continue
                if not request.app.state.limiter.allow(f"whatsapp:{tenant.id}:{sender}"):
                    logger.warning("too many WhatsApp messages from one sender")
                    continue
                # Meta wants a quick answer, so the reply is worked out afterwards.
                background.add_task(answer, services, tenant, message)
    return {"status": "ok"}
