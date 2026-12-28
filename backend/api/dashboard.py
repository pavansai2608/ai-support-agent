"""What staff see. Every query is limited to the caller's business."""

import uuid
from datetime import UTC, date, datetime, timedelta
from enum import IntEnum
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Date, cast, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import ServicesDep, StaffCaller
from backend.db.models import Conversation, LLMCall, Message, Ticket

router = APIRouter(prefix="/v1/dashboard", tags=["dashboard"])

PAGE = 25


class Period(IntEnum):
    WEEK = 7
    MONTH = 30
    QUARTER = 90


class Day(BaseModel):
    day: date
    conversations: int


class Overview(BaseModel):
    days: int
    conversations: int
    questions: int
    passed_on: int  # conversations with a ticket
    open_tickets: int
    cost_usd: float  # list price of the tokens used
    cost_per_conversation_usd: float
    median_response_ms: int | None
    slow_response_ms: int | None  # 95 in 100 replies were faster than this
    daily: list[Day]


class ConversationRow(BaseModel):
    id: uuid.UUID
    channel: str
    started_at: datetime
    first_question: str
    questions: int
    cost_usd: float
    average_response_ms: int | None
    has_ticket: bool


class ConversationPage(BaseModel):
    items: list[ConversationRow]
    total: int
    page_size: int


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    content: str
    route: str | None
    language: str | None
    answered: bool | None
    latency_ms: int | None
    created_at: datetime


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    reason: str
    summary: str
    status: str
    contact: str | None
    created_at: datetime


class ConversationDetail(BaseModel):
    id: uuid.UUID
    channel: str
    started_at: datetime
    cost_usd: float
    messages: list[MessageOut]
    tickets: list[TicketOut]


def created_at_utc(since: datetime) -> datetime:
    """Plain timestamp columns hold UTC without a zone."""
    return since.astimezone(UTC).replace(tzinfo=None)


async def daily_conversations(
    session: AsyncSession, tenant_id: uuid.UUID, days: int, zone: str
) -> tuple[datetime, list[Day]]:
    """The start of the period, and a count for every day in it, quiet days included."""
    today = datetime.now(ZoneInfo(zone)).date()
    first = today - timedelta(days=days - 1)
    since = created_at_utc(datetime.combine(first, datetime.min.time(), ZoneInfo(zone)))
    local = func.timezone(zone, func.timezone("UTC", Conversation.created_at))
    day = cast(local, Date)
    counts = dict(
        (
            await session.execute(
                select(day, func.count())
                .where(Conversation.tenant_id == tenant_id, Conversation.created_at >= since)
                .group_by(day)
            )
        ).all()
    )
    dates = [first + timedelta(days=offset) for offset in range(days)]
    return since, [Day(day=each, conversations=counts.get(each, 0)) for each in dates]


@router.get("/overview", response_model=Overview)
async def overview(
    caller: StaffCaller,
    services: ServicesDep,
    days: Annotated[Period, Query()] = Period.MONTH,
) -> Overview:
    tenant_id = caller.tenant.id
    async with services.sessions() as session:
        since, daily = await daily_conversations(
            session, tenant_id, days, services.settings.business_timezone
        )
        conversations = sum(each.conversations for each in daily)
        replies = (Message.tenant_id == tenant_id, Message.role == "assistant")
        questions, median, slow = (
            await session.execute(
                select(
                    func.count(),
                    func.percentile_cont(0.5).within_group(Message.latency_ms),
                    func.percentile_cont(0.95).within_group(Message.latency_ms),
                ).where(*replies, Message.created_at >= since)
            )
        ).one()
        passed_on = await session.scalar(
            select(func.count(func.distinct(Ticket.conversation_id))).where(
                Ticket.tenant_id == tenant_id, Ticket.created_at >= since
            )
        )
        open_tickets = await session.scalar(
            select(func.count()).where(Ticket.tenant_id == tenant_id, Ticket.status == "open")
        )
        cost, conversation_cost = (
            await session.execute(
                select(
                    func.coalesce(func.sum(LLMCall.cost_usd), 0.0),
                    func.coalesce(
                        func.sum(LLMCall.cost_usd).filter(LLMCall.conversation_id.is_not(None)), 0.0
                    ),
                ).where(LLMCall.tenant_id == tenant_id, LLMCall.created_at >= since)
            )
        ).one()
    return Overview(
        days=days,
        conversations=conversations,
        questions=questions,
        passed_on=passed_on,
        open_tickets=open_tickets,
        cost_usd=cost,
        cost_per_conversation_usd=conversation_cost / conversations if conversations else 0.0,
        median_response_ms=None if median is None else round(median),
        slow_response_ms=None if slow is None else round(slow),
        daily=daily,
    )


@router.get("/conversations", response_model=ConversationPage)
async def conversations(
    caller: StaffCaller,
    services: ServicesDep,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> ConversationPage:
    tenant_id = caller.tenant.id
    async with services.sessions() as session:
        total = await session.scalar(
            select(func.count()).where(Conversation.tenant_id == tenant_id)
        )
        rows = (
            await session.scalars(
                select(Conversation)
                .where(Conversation.tenant_id == tenant_id)
                .order_by(Conversation.created_at.desc(), Conversation.id)
                .limit(PAGE)
                .offset((page - 1) * PAGE)
            )
        ).all()
        ids = [row.id for row in rows]
        messages = (
            await session.scalars(
                select(Message)
                .where(Message.tenant_id == tenant_id, Message.conversation_id.in_(ids))
                .order_by(Message.created_at)
            )
        ).all()
        costs = dict(
            (
                await session.execute(
                    select(LLMCall.conversation_id, func.sum(LLMCall.cost_usd))
                    .where(LLMCall.tenant_id == tenant_id, LLMCall.conversation_id.in_(ids))
                    .group_by(LLMCall.conversation_id)
                )
            ).all()
        )
        ticketed = set(
            await session.scalars(
                select(Ticket.conversation_id).where(
                    Ticket.tenant_id == tenant_id, Ticket.conversation_id.in_(ids)
                )
            )
        )
    items = []
    for row in rows:
        mine = [message for message in messages if message.conversation_id == row.id]
        asked = [message.content for message in mine if message.role == "user"]
        times = [message.latency_ms for message in mine if message.latency_ms is not None]
        items.append(
            ConversationRow(
                id=row.id,
                channel=row.channel,
                started_at=row.created_at.replace(tzinfo=UTC),
                first_question=asked[0][:200] if asked else "",
                questions=len(asked),
                cost_usd=costs.get(row.id, 0.0),
                average_response_ms=round(sum(times) / len(times)) if times else None,
                has_ticket=row.id in ticketed,
            )
        )
    return ConversationPage(items=items, total=total, page_size=PAGE)


def aware(item: MessageOut | TicketOut) -> MessageOut | TicketOut:
    return item.model_copy(update={"created_at": item.created_at.replace(tzinfo=UTC)})


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def conversation(
    conversation_id: uuid.UUID, caller: StaffCaller, services: ServicesDep
) -> ConversationDetail:
    tenant_id = caller.tenant.id
    async with services.sessions() as session:
        found = await session.scalar(
            select(Conversation).where(
                Conversation.id == conversation_id, Conversation.tenant_id == tenant_id
            )
        )
        if found is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No such conversation")
        messages = await session.scalars(
            select(Message)
            .where(Message.tenant_id == tenant_id, Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(500)
        )
        messages = [aware(MessageOut.model_validate(each)) for each in messages]
        tickets = await session.scalars(
            select(Ticket)
            .where(Ticket.tenant_id == tenant_id, Ticket.conversation_id == conversation_id)
            .order_by(Ticket.created_at)
        )
        tickets = [aware(TicketOut.model_validate(each)) for each in tickets]
        cost = await session.scalar(
            select(func.coalesce(func.sum(LLMCall.cost_usd), 0.0)).where(
                LLMCall.tenant_id == tenant_id, LLMCall.conversation_id == conversation_id
            )
        )
    return ConversationDetail(
        id=found.id,
        channel=found.channel,
        started_at=found.created_at.replace(tzinfo=UTC),
        cost_usd=cost,
        messages=messages,
        tickets=tickets,
    )


@router.get("/tickets", response_model=list[TicketOut])
async def tickets(caller: StaffCaller, services: ServicesDep) -> list[TicketOut]:
    """Open ones first, newest first."""
    async with services.sessions() as session:
        rows = await session.scalars(
            select(Ticket)
            .where(Ticket.tenant_id == caller.tenant.id)
            .order_by((Ticket.status == "open").desc(), Ticket.created_at.desc())
            .limit(200)
        )
        return [aware(TicketOut.model_validate(each)) for each in rows]


class TicketStatus(BaseModel):
    status: Literal["open", "closed"]


@router.put("/tickets/{ticket_id}/status", response_model=TicketOut)
async def set_ticket_status(
    ticket_id: uuid.UUID, body: TicketStatus, caller: StaffCaller, services: ServicesDep
) -> TicketOut:
    """Closed once staff have dealt with it. A later request then opens a new ticket."""
    async with services.sessions() as session:
        ticket = await session.scalar(
            select(Ticket).where(Ticket.id == ticket_id, Ticket.tenant_id == caller.tenant.id)
        )
        if ticket is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No such ticket")
        ticket.status = body.status
        try:
            await session.commit()
        except IntegrityError:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "This conversation already has a newer open request.",
            ) from None
        return aware(TicketOut.model_validate(ticket))
