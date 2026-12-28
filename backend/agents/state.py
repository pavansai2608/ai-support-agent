"""What the agents know about the message being handled."""

import uuid
from typing import TypedDict

from backend.agents.language import Language
from backend.rag.answer import Citation


class Slip(TypedDict, total=False):
    """A booking as the widget shows it: to be confirmed, or made."""

    state: str  # "confirm" or "booked"
    service: str
    date: str
    time: str
    price: str
    reference: str | None
    payment_url: str | None
    payment_due: bool  # False for a free service


class ChatState(TypedDict, total=False):
    tenant_id: uuid.UUID
    business: str
    conversation_id: uuid.UUID
    message: str  # personal data already replaced by placeholders
    contact: str  # the real phone numbers or emails found in the message, for the ticket
    history: list[tuple[str, str]]  # (role, content), oldest first
    channel: str
    sender: str  # the customer's number, when the channel itself tells us
    booking_active: bool  # a booking is half collected in this conversation

    route: str
    language: Language
    english_query: str

    reply: str
    answered: bool
    citations: list[Citation]
    ticket_id: uuid.UUID | None
    booking: Slip
