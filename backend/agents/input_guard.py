"""First step for every message: block obvious attacks, answer "can I talk in Telugu?", and note
contact details."""

import re
import uuid

from sqlalchemy import select

from backend.agents.draft import load_draft, save_draft, yes_or_no
from backend.agents.handoff import reference
from backend.agents.language import Language, asks_to_use_a_language, detect
from backend.agents.messages import CONTACT_NOTED, LANGUAGES, fixed
from backend.agents.state import ChatState
from backend.db.models import Ticket
from backend.guardrails.injection import looks_like_injection
from backend.services import Services

# A message with this little text besides the phone number or email is just contact details.
CONTACT_ONLY_LETTERS = 30


def is_only_contact(message: str) -> bool:
    """Whether a message is little more than phone numbers or emails (now placeholders)."""
    rest = message
    for kind in ("PHONE", "EMAIL", "ID", "CARD", "PAN"):
        rest = rest.replace(f"[{kind}_1]", "")
    return len(rest.strip()) <= CONTACT_ONLY_LETTERS and "?" not in rest


# Words that can surround a phone number without saying anything else.
FILLER = set(
    "my number phone mobile no is it its here this call me on at and email mail id the "
    "mera phone nambar hai ye yeh naa na idi meeru cheyandi "
    "मेरा नंबर फ़ोन फोन है ये यह నా నంబర్ ఫోన్ ఇది".split()
)


def is_bare_contact(message: str) -> bool:
    """Nothing but contact details and filler words, so a model would learn nothing from it."""
    rest = re.sub(r"\[(PHONE|EMAIL|ID|CARD|PAN)_\d+\]", " ", message)
    return all(word in FILLER for word in re.split(r"[\s.,:;!।-]+", rest.lower()) if word)


async def note_on_ticket(services: Services, state: ChatState) -> uuid.UUID | None:
    """Adds the customer's phone or email to the open ticket, if there is one."""
    async with services.sessions() as session:
        ticket = await session.scalar(
            select(Ticket).where(
                Ticket.tenant_id == state["tenant_id"],
                Ticket.conversation_id == state["conversation_id"],
                Ticket.status == "open",
            )
        )
        if ticket is None:
            return None
        if state["contact"] not in (ticket.contact or ""):
            ticket.contact = ", ".join(filter(None, [ticket.contact, state["contact"]]))[:500]
        await session.commit()
        return ticket.id


async def check_input(services: Services, state: ChatState) -> ChatState:
    tenant_id, conversation_id = state["tenant_id"], state["conversation_id"]
    draft = await load_draft(services, tenant_id, conversation_id)
    # "yes" counts only as the very next message. After anything else, the booking is shown again.
    if draft and draft.get("awaiting") and not yes_or_no(state["message"]):
        draft["awaiting"] = False
        await save_draft(services, tenant_id, conversation_id, draft)

    if looks_like_injection(state["message"]):
        return {"route": "blocked", "language": detect(state["message"])}

    if asked_in := asks_to_use_a_language(state["message"]):
        return {
            "route": "language",
            "language": asked_in,
            "reply": fixed(LANGUAGES, asked_in),
            "answered": True,
            "citations": [],
        }

    contact = state.get("contact")
    ticket_id = await note_on_ticket(services, state) if contact else None
    if draft:
        # "yes", "no" or a phone number continues the booking without asking the router.
        if yes_or_no(state["message"]) or (contact and is_only_contact(state["message"])):
            return {"route": "booking", "language": Language(**draft["language"])}
        return {"route": "continue", "booking_active": True}
    if ticket_id is None or not is_only_contact(state["message"]):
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
