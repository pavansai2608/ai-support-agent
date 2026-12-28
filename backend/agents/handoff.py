"""Passes a conversation to a person by opening a ticket."""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.agents.messages import HANDOFF, UNANSWERED, fixed
from backend.agents.state import ChatState
from backend.db.models import Ticket
from backend.services import Services


def reference(ticket_id: uuid.UUID) -> str:
    return ticket_id.hex[:8].upper()


async def open_ticket(
    services: Services,
    state: ChatState,
    reason: str,
    note: str | None = None,
    contact: str | None = None,
) -> uuid.UUID:
    """One open ticket per conversation: asking twice does not create a second one.

    A `note` is something staff must do, so it is added to a ticket that is already open.
    """
    contact = contact or state.get("contact") or state.get("sender") or None
    try:
        return await _save(services, state, reason, note, contact)
    except IntegrityError:
        # Another message opened the ticket a moment ago. Add to that one.
        return await _save(services, state, reason, note, contact)


async def _save(
    services: Services, state: ChatState, reason: str, note: str | None, contact: str | None
) -> uuid.UUID:
    async with services.sessions() as session:
        ticket = await session.scalar(
            select(Ticket).where(
                Ticket.tenant_id == state["tenant_id"],
                Ticket.conversation_id == state["conversation_id"],
                Ticket.status == "open",
            )
        )
        if ticket is None:
            ticket = Ticket(
                tenant_id=state["tenant_id"],
                conversation_id=state["conversation_id"],
                reason=reason,
                summary=(note or state.get("english_query") or state["message"])[:1000],
                contact=contact,
            )
            session.add(ticket)
            await session.commit()
        elif note:
            if note not in ticket.summary:
                ticket.summary = f"{ticket.summary}\n{note}"[:2000]
            if contact and contact not in (ticket.contact or ""):
                ticket.contact = ", ".join(filter(None, [ticket.contact, contact]))[:500]
            await session.commit()
        return ticket.id


async def hand_over(
    services: Services, state: ChatState, reason: str = "needs a person", note: str | None = None
) -> ChatState:
    ticket_id = await open_ticket(services, state, reason, note)
    return {
        "reply": fixed(HANDOFF, state["language"], ticket=reference(ticket_id)),
        "answered": True,
        "citations": [],
        "ticket_id": ticket_id,
    }


async def hand_over_unanswered(services: Services, state: ChatState) -> ChatState:
    """The documents do not answer: say so honestly, then pass the question to a person."""
    # Every unanswered question is put on the ticket, not only the first one.
    question = (state.get("english_query") or state["message"])[:1000]
    result = await hand_over(services, state, "not answered by the documents", question)
    admission = fixed(UNANSWERED, state["language"])
    return result | {"reply": f"{admission} {result['reply']}", "answered": False}
