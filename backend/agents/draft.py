"""The half-collected booking kept between messages, and plain yes/no replies."""

import re
import unicodedata
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from backend.db.models import Conversation
from backend.services import Services

YES = {
    "yes", "y", "yeah", "yep", "ok", "okay", "confirm", "confirmed", "yes please", "yes confirm",
    "ok confirm", "haan", "haa", "han", "ha", "ji", "ji haan", "haan ji", "theek hai", "thik hai",
    "haan confirm", "avunu", "sare", "avunu confirm",
    "हाँ", "हां", "जी", "जी हाँ", "जी हां", "ठीक है", "ओके", "అవును", "సరే", "ఓకే",
}  # fmt: skip
NO = {
    "no", "n", "nope", "no thanks", "cancel", "dont", "do not book", "dont book", "nahi", "nahin",
    "vaddu", "kaadu", "नहीं", "नही", "मत करो", "వద్దు", "కాదు",
}  # fmt: skip


def yes_or_no(message: str) -> str | None:
    """Only a whole message that is plainly yes or no counts. Anything longer is read again."""
    if "?" in message:
        return None
    text = unicodedata.normalize("NFC", message).lower()
    text = " ".join(re.sub(r"[.,!।'’]", "", text).split())
    if text in YES:
        return "yes"
    return "no" if text in NO else None


async def load_draft(
    services: Services, tenant_id: uuid.UUID, conversation_id: uuid.UUID
) -> dict | None:
    """The booking in progress, unless it has been left for too long."""
    async with services.sessions() as session:
        draft = await session.scalar(
            select(Conversation.booking_draft).where(
                Conversation.id == conversation_id, Conversation.tenant_id == tenant_id
            )
        )
    if not draft:
        return None
    age = datetime.now(UTC) - datetime.fromisoformat(draft["updated"])
    if age > timedelta(minutes=services.settings.booking_draft_minutes):
        return None
    return draft


async def save_draft(
    services: Services, tenant_id: uuid.UUID, conversation_id: uuid.UUID, draft: dict | None
) -> None:
    if draft is not None:
        draft["updated"] = datetime.now(UTC).isoformat()
    async with services.sessions() as session:
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id, Conversation.tenant_id == tenant_id)
            .values(booking_draft=draft)
        )
        await session.commit()
