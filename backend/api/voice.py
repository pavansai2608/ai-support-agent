"""Vapi's "custom LLM": on each turn of a call it asks here what to say.

In Vapi set the custom LLM URL to https://<server>/v1/voice/<business slug> and the API key to
VAPI_WEBHOOK_SECRET.
"""

import hmac
import re
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from backend.agents.conversation import find_conversation, reply_to
from backend.api.deps import ServicesDep, limit_by_address
from backend.channels.voice import ASK, completion, spoken, stream
from backend.db.models import Tenant

router = APIRouter(prefix="/v1/voice", tags=["voice"])

NUMBER = re.compile(r"^\+?\d{7,15}$")


class VoiceMessage(BaseModel):
    role: str = Field(max_length=20)
    content: Any = None


class Customer(BaseModel):
    number: str | None = None


class Call(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    customer: Customer | None = None


class VoiceRequest(BaseModel):
    """Vapi sends more than this; the rest is ignored."""

    messages: list[VoiceMessage] = Field(max_length=500)
    stream: bool = False
    call: Call
    customer: Customer | None = None


def last_words(messages: list[VoiceMessage]) -> str:
    """Only what the caller just said. Earlier turns come from our own records."""
    for message in reversed(messages):
        if message.role == "user" and isinstance(message.content, str):
            return message.content.strip()[:1000]
    return ""


@router.post("/{slug}/chat/completions")
async def turn(slug: str, body: VoiceRequest, request: Request, services: ServicesDep):
    secret = services.settings.vapi_webhook_secret.get_secret_value()
    if not secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Voice is not set up")
    given = request.headers.get("authorization", "")
    if not hmac.compare_digest(f"Bearer {secret}".encode(), given.encode()):
        limit_by_address(request, "voice-bad-secret")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad secret")
    async with services.sessions() as session:
        tenant = await session.scalar(select(Tenant).where(Tenant.slug == slug[:60]))
    if tenant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such business")
    if not request.app.state.limiter.allow(f"voice:{tenant.id}:{body.call.id}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests")

    text = ASK
    if words := last_words(body.messages):
        customer = body.call.customer or body.customer
        number = customer.number if customer and customer.number else ""
        conversation = await find_conversation(services, tenant.id, "voice", body.call.id)
        state = await reply_to(
            services,
            tenant,
            words,
            conversation,
            "voice",
            sender=number if NUMBER.match(number) else None,
        )
        text = spoken(state["reply"], shorten=state["route"] == "faq")
    if body.stream:
        return StreamingResponse(stream(text), media_type="text/event-stream")
    return JSONResponse(completion(text))
