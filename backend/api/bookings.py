"""What a business offers for booking. Needs the secret API key."""

from datetime import time

from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select

from backend.api.deps import AdminCaller, ServicesDep
from backend.db.models import Service, Tenant

router = APIRouter(prefix="/v1", tags=["booking"])


class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[^<>{}\n]+$")
    price_paise: int = Field(ge=0, le=10_000_000, strict=True)  # whole paise, never a float
    minutes: int = Field(ge=5, le=480)

    @field_validator("name")
    @classmethod
    def tidy(cls, value: str) -> str:
        return value.strip()

    @field_validator("price_paise")
    @classmethod
    def payable(cls, value: int) -> int:
        if 0 < value < 100:
            raise ValueError("The smallest payable amount is 100 paise (Rs. 1)")
        return value


class BookingSettings(BaseModel):
    opens: time
    closes: time
    closed_weekdays: list[int] = Field(default=[], max_length=6)  # 0 is Monday
    services: list[ServiceIn] = Field(max_length=50)

    @model_validator(mode="after")
    def consistent(self) -> "BookingSettings":
        if self.opens >= self.closes:
            raise ValueError("opens must be earlier than closes")
        if any(day not in range(7) for day in self.closed_weekdays):
            raise ValueError("closed_weekdays uses 0 (Monday) to 6 (Sunday)")
        names = [service.name.casefold() for service in self.services]
        if len(names) != len(set(names)):
            raise ValueError("two services have the same name")
        return self


@router.put("/booking-settings", response_model=BookingSettings)
async def replace_booking_settings(
    body: BookingSettings, caller: AdminCaller, services: ServicesDep
) -> BookingSettings:
    tenant_id = caller.tenant.id
    async with services.sessions() as session:
        tenant = await session.get(Tenant, tenant_id)
        tenant.opens_at, tenant.closes_at = body.opens, body.closes
        tenant.closed_weekdays = sorted(set(body.closed_weekdays))
        existing = {
            row.name.casefold(): row
            for row in await session.scalars(select(Service).where(Service.tenant_id == tenant_id))
        }
        # Services left out are switched off, not deleted: old bookings still refer to them.
        for row in existing.values():
            row.active = False
        for wanted in body.services:
            row = existing.get(wanted.name.casefold())
            if row is None:
                row = Service(tenant_id=tenant_id)
                session.add(row)
            row.name, row.price_paise = wanted.name, wanted.price_paise
            row.minutes, row.active = wanted.minutes, True
        await session.commit()
    return body


@router.get("/booking-settings", response_model=BookingSettings | None)
async def read_booking_settings(
    caller: AdminCaller, services: ServicesDep
) -> BookingSettings | None:
    tenant_id = caller.tenant.id
    async with services.sessions() as session:
        tenant = await session.get(Tenant, tenant_id)
        if tenant.opens_at is None:
            return None
        rows = await session.scalars(
            select(Service)
            .where(Service.tenant_id == tenant_id, Service.active)
            .order_by(Service.name)
        )
        offered = [
            ServiceIn(name=row.name, price_paise=row.price_paise, minutes=row.minutes)
            for row in rows
        ]
    return BookingSettings(
        opens=tenant.opens_at,
        closes=tenant.closes_at,
        closed_weekdays=tenant.closed_weekdays,
        services=offered,
    )
