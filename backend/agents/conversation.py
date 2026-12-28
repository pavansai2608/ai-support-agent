"""Saves the conversation around each run of the agents."""

import time
import uuid

from sqlalchemy import select

from backend.agents.graph import run_agents
from backend.agents.state import ChatState
from backend.db.models import Conversation, Message, Tenant
from backend.guardrails.pii import contact_details, mask
from backend.llm.client import current_conversation
from backend.services import Services


class UnknownConversation(Exception):
    pass


async def load_history(
    services: Services, tenant_id: uuid.UUID, conversation_id: uuid.UUID
) -> list[tuple[str, str]]:
    async with services.sessions() as session:
        rows = await session.execute(
            select(Message.role, Message.content)
            .where(Message.tenant_id == tenant_id, Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(services.settings.history_messages)
        )
        return [(role, content) for role, content in reversed(rows.all())]


async def find_conversation(
    services: Services, tenant_id: uuid.UUID, channel: str, external_id: str
) -> uuid.UUID:
    """The conversation a WhatsApp sender or a call already has, or a new one."""
    async with services.sessions() as session:
        found = await session.scalar(
            select(Conversation.id)
            .where(
                Conversation.tenant_id == tenant_id,
                Conversation.channel == channel,
                Conversation.external_id == external_id,
            )
            .order_by(Conversation.created_at.desc())
            .limit(1)
        )
        if found is None:
            conversation = Conversation(
                tenant_id=tenant_id, channel=channel, external_id=external_id
            )
            session.add(conversation)
            await session.commit()
            found = conversation.id
        return found


async def open_conversation(
    services: Services, tenant_id: uuid.UUID, conversation_id: uuid.UUID | None, channel: str
) -> uuid.UUID:
    async with services.sessions() as session:
        if conversation_id is None:
            conversation = Conversation(tenant_id=tenant_id, channel=channel)
            session.add(conversation)
            await session.commit()
            return conversation.id
        # The channel must match too: the public widget key cannot continue a server's conversation.
        found = await session.scalar(
            select(Conversation.id).where(
                Conversation.id == conversation_id,
                Conversation.tenant_id == tenant_id,
                Conversation.channel == channel,
            )
        )
        if found is None:
            raise UnknownConversation
        return found


async def reply_to(
    services: Services,
    tenant: Tenant,
    message: str,
    conversation_id: uuid.UUID | None,
    channel: str,
    sender: str | None = None,
) -> ChatState:
    """Every channel sends customer messages through here."""
    started = time.perf_counter()
    conversation_id = await open_conversation(services, tenant.id, conversation_id, channel)
    history = await load_history(services, tenant.id, conversation_id)
    # From here on only the placeholders are used; the real values go to ticket fields.
    masked = mask(message)
    token = current_conversation.set(conversation_id)
    try:
        state = await run_agents(
            services,
            ChatState(
                tenant_id=tenant.id,
                business=tenant.name,
                conversation_id=conversation_id,
                message=masked.text,
                contact=contact_details(masked),
                history=history,
                channel=channel,
                sender=sender or "",
            ),
        )
    finally:
        current_conversation.reset(token)
    shared = {
        "tenant_id": tenant.id,
        "conversation_id": conversation_id,
        "language": state["language"].key,
        "route": state["route"],
    }
    async with services.sessions() as session:
        session.add(Message(role="user", content=masked.text, **shared))
        await session.flush()
        session.add(
            Message(
                role="assistant",
                content=state["reply"],
                answered=state["answered"],
                latency_ms=int((time.perf_counter() - started) * 1000),
                **shared,
            )
        )
        await session.commit()
    return state
