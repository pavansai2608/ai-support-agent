"""Database tables. Every table that holds business data has a tenant_id."""

import uuid
from datetime import datetime, time

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


def new_id() -> uuid.UUID:
    return uuid.uuid4()


def tenant_column() -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    # Only a hash of the secret API key is stored.
    api_key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # The widget key is public by design: it can only chat.
    widget_key: Mapped[str] = mapped_column(String(80), unique=True)
    # Booking settings, in the business's local time. No services means booking is off.
    opens_at: Mapped[time | None]
    closes_at: Mapped[time | None]
    closed_weekdays: Mapped[list[int]] = mapped_column(ARRAY(Integer), server_default="{}")
    # Set only by the operator: the service account can see every calendar shared with it.
    calendar_id: Mapped[str | None] = mapped_column(String(200), unique=True)
    # Set only by the operator: messages to this WhatsApp number belong to this business.
    whatsapp_phone_number_id: Mapped[str | None] = mapped_column(String(40), unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class StaffUser(Base):
    __tablename__ = "staff_users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class StaffSession(Base):
    """A signed-in member of staff. Only a hash of the token is stored."""

    __tablename__ = "staff_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    staff_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("staff_users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    source_type: Mapped[str] = mapped_column(String(10))  # "pdf" or "url"
    source: Mapped[str] = mapped_column(String(2000))  # file name or web address
    status: Mapped[str] = mapped_column(String(12), default="processing")
    error: Mapped[str | None] = mapped_column(Text)
    chunk_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LLMCall(Base):
    """One row per attempt to call a model, for latency and cost reporting."""

    __tablename__ = "llm_calls"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    purpose: Mapped[str] = mapped_column(String(30))
    # The conversation this call was made for, when it was made for one.
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), index=True
    )
    provider: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    cost_usd: Mapped[float] = mapped_column(default=0.0)
    latency_ms: Mapped[int] = mapped_column(default=0)
    cached: Mapped[bool] = mapped_column(default=False)
    error: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LLMCache(Base):
    __tablename__ = "llm_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    response: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    channel: Mapped[str] = mapped_column(String(20))  # "api", "widget", "whatsapp", "voice"
    # The channel's own name for this conversation: a WhatsApp sender or a call id.
    external_id: Mapped[str | None] = mapped_column(String(128), index=True)
    # A booking being collected over several messages.
    booking_draft: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


def conversation_column() -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)


class ReceivedMessage(Base):
    """Ids of messages already taken in, so a repeated delivery is answered once."""

    __tablename__ = "received_messages"

    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    conversation_id: Mapped[uuid.UUID] = conversation_column()
    role: Mapped[str] = mapped_column(String(10))  # "user" or "assistant"
    content: Mapped[str] = mapped_column(Text)
    route: Mapped[str | None] = mapped_column(String(20))
    language: Mapped[str | None] = mapped_column(String(10))  # e.g. "te-latin"
    answered: Mapped[bool | None]
    latency_ms: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())


class Ticket(Base):
    """A request passed to a person."""

    __tablename__ = "tickets"
    __table_args__ = (
        Index(
            "ix_tickets_one_open",
            "conversation_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    conversation_id: Mapped[uuid.UUID] = conversation_column()
    reason: Mapped[str] = mapped_column(String(40))
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="open")
    # Real phone numbers or email addresses the customer gave, so staff can reach them.
    contact: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Service(Base):
    """Something a customer can book. The price is the only source of amounts."""

    __tablename__ = "services"
    __table_args__ = (UniqueConstraint("tenant_id", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    name: Mapped[str] = mapped_column(String(100))
    price_paise: Mapped[int]
    minutes: Mapped[int]
    active: Mapped[bool] = mapped_column(default=True)


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        # The database itself refuses two live bookings that overlap for one business.
        ExcludeConstraint(
            ("tenant_id", "="),
            (func.tstzrange(text("starts_at"), text("ends_at")), "&&"),
            where=text("status <> 'cancelled'"),
            using="gist",
            name="bookings_no_overlap",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    tenant_id: Mapped[uuid.UUID] = tenant_column()
    conversation_id: Mapped[uuid.UUID] = conversation_column()
    service_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("services.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    contact: Mapped[str] = mapped_column(String(500))  # the customer's real phone or email
    status: Mapped[str] = mapped_column(String(10), default="booked")  # or "cancelled"
    price_paise: Mapped[int]  # copied from the service when booked
    payment_status: Mapped[str] = mapped_column(String(10), default="unpaid")  # or "paid"
    payment_link_id: Mapped[str | None] = mapped_column(String(60), unique=True)
    payment_link_url: Mapped[str | None] = mapped_column(String(300))
    calendar_event_id: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
