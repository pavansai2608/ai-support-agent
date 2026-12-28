"""The chat endpoint used by servers and the website widget."""

import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from backend.agents.conversation import UnknownConversation, reply_to
from backend.agents.handoff import reference
from backend.api.deps import ChatCaller, ServicesDep
from backend.rag.answer import Citation

router = APIRouter(prefix="/v1", tags=["chat"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: uuid.UUID | None = None

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("The message is empty")
        return value.strip()


class BookingSlip(BaseModel):
    state: Literal["confirm", "booked"]
    service: str
    date: str
    time: str
    price: str
    reference: str | None = None
    payment_url: str | None = None
    payment_due: bool = False


class WidgetInfo(BaseModel):
    business: str


class ChatOut(BaseModel):
    conversation_id: uuid.UUID
    reply: str
    language: str
    route: str
    answered: bool
    citations: list[Citation]
    ticket: str | None
    booking: BookingSlip | None = None


@router.get("/widget-info", response_model=WidgetInfo)
async def widget_info(caller: ChatCaller) -> WidgetInfo:
    """The name shown at the top of the chat. Also tells the page whether its key works."""
    return WidgetInfo(business=caller.tenant.name)


@router.post("/chat", response_model=ChatOut)
async def chat(body: ChatIn, caller: ChatCaller, services: ServicesDep) -> ChatOut:
    channel = "api" if caller.is_secret else "widget"
    try:
        state = await reply_to(services, caller.tenant, body.message, body.conversation_id, channel)
    except UnknownConversation:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such conversation") from None
    ticket = state.get("ticket_id")
    return ChatOut(
        conversation_id=state["conversation_id"],
        reply=state["reply"],
        language=state["language"].key,
        route=state["route"],
        answered=state["answered"],
        citations=state["citations"],
        ticket=reference(ticket) if ticket else None,
        booking=state.get("booking"),
    )
