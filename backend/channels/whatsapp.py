"""WhatsApp messages: what Meta sends, and how each one is answered."""

import asyncio
import logging
import uuid
from weakref import WeakValueDictionary

from pydantic import BaseModel, Field

from backend.agents.conversation import find_conversation, reply_to
from backend.agents.handoff import open_ticket
from backend.db.models import Tenant
from backend.integrations.whatsapp import WhatsAppError
from backend.services import Services

logger = logging.getLogger(__name__)

TEXT_ONLY = "Please send your question as text. कृपया अपना सवाल लिखकर भेजें। దయచేసి మీ ప్రశ్నను టైప్ చేసి పంపండి."


class Text(BaseModel):
    body: str


class IncomingMessage(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: str
    text: Text | None = None
    sender: str | None = Field(default=None, alias="from", pattern=r"^\d{6,20}$")
    user_id: str | None = Field(default=None, alias="from_user_id", max_length=128)


class Metadata(BaseModel):
    phone_number_id: str = Field(max_length=40)


class DeliveryError(BaseModel):
    code: int | None = None
    title: str | None = None


class DeliveryReport(BaseModel):
    """What became of a reply. Every field is optional so a new shape is not rejected."""

    status: str = ""
    errors: list[DeliveryError] = []


class Value(BaseModel):
    metadata: Metadata | None = None
    messages: list[IncomingMessage] = []  # delivery reports have none
    statuses: list[DeliveryReport] = []


class Change(BaseModel):
    field: str
    value: Value


class Entry(BaseModel):
    changes: list[Change] = []


class Notification(BaseModel):
    object: str
    entry: list[Entry] = []


# One customer's messages are answered one at a time, in the order they arrived.
_turns: WeakValueDictionary[tuple[uuid.UUID, str], asyncio.Lock] = WeakValueDictionary()


async def answer(services: Services, tenant: Tenant, message: IncomingMessage) -> None:
    sender = message.sender or message.user_id or ""
    number = tenant.whatsapp_phone_number_id or ""
    async with _turns.setdefault((tenant.id, sender), asyncio.Lock()):
        if message.type != "text" or not message.text or not message.text.body.strip():
            state, reply = None, TEXT_ONLY
        else:
            conversation = await find_conversation(services, tenant.id, "whatsapp", sender)
            state = await reply_to(
                services,
                tenant,
                message.text.body.strip()[:1000],
                conversation,
                "whatsapp",
                sender=f"+{message.sender}" if message.sender else None,
            )
            reply = state["reply"]
        # A customer with a WhatsApp username may have no number, only a user id.
        recipient = {"to": f"+{message.sender}"} if message.sender else {"recipient": sender}
        try:
            await services.whatsapp.send_text(number, recipient, reply)
        except WhatsAppError as error:
            logger.error("could not send a WhatsApp reply: %s", error)
            if state:
                await open_ticket(services, state, "reply could not be sent")
