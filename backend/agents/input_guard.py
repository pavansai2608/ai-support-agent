"""First step for every message: block obvious attacks, and note contact details."""

from sqlalchemy import select

from backend.agents.handoff import reference
from backend.agents.language import detect
from backend.agents.messages import CONTACT_NOTED, fixed
from backend.agents.state import ChatState
from backend.db.models import Ticket
from backend.guardrails.injection import looks_like_injection
from backend.services import Services

# A message with this little text besides the phone number or email is just contact details.
CONTACT_ONLY_LETTERS = 30


async def check_input(services: Services, state: ChatState) -> ChatState:
    if looks_like_injection(state["message"]):
        return {"route": "blocked", "language": detect(state["message"])}

    contact = state.get("contact")
    if not contact:
        return {"route": "continue"}
    async with services.sessions() as session:
        ticket = await session.scalar(
            select(Ticket).where(
                Ticket.tenant_id == state["tenant_id"],
                Ticket.conversation_id == state["conversation_id"],
                Ticket.status == "open",
            )
        )
        if ticket is None:
            return {"route": "continue"}
        ticket.contact = ", ".join(filter(None, [ticket.contact, contact]))[:500]
        await session.commit()
        ticket_id = ticket.id

    rest = state["message"]
    for kind in ("PHONE", "EMAIL", "ID", "CARD", "PAN"):
        rest = rest.replace(f"[{kind}_1]", "")
    if len(rest.strip()) > CONTACT_ONLY_LETTERS or "?" in rest:
        return {"route": "continue"}
    language = detect(state["message"])
    return {
        "route": "contact",
        "language": language,
        "reply": fixed(CONTACT_NOTED, language, ticket=reference(ticket_id)),
        "answered": True,
        "citations": [],
        "ticket_id": ticket_id,
    }
