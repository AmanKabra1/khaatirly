from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

OrderStatus = Literal["pending", "placed", "accepted", "cooking", "ready", "served", "cancelled"]


class JoinTable(BaseModel):
    qr_token: str = Field(max_length=100)
    pin: str = Field(pattern=r"^\d{4}$")


class GuestSession(BaseModel):
    token: str
    table: str
    restaurant_name: str


class LineIn(BaseModel):
    item_id: UUID
    qty: int = Field(ge=1, le=20)
    options: list[str] = Field(default=[], max_length=15)
    note: str = Field(default="", max_length=140)


class OrderIn(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=64)
    lines: list[LineIn] = Field(min_length=1, max_length=40)
    # The random key kept on the phone. Saved only now that something is ordered.
    visitor: str | None = Field(default=None, min_length=8, max_length=64)


class LineOut(BaseModel):
    name: str
    qty: int
    options: list[str]
    note: str
    unit_price_paise: int
    station: str = ""
    ready: bool = False


class OrderOut(BaseModel):
    id: UUID
    status: OrderStatus
    created_at: datetime
    lines: list[LineOut]
    total_paise: int
    cancel_reason: str | None = None
    table: str | None = None
    waiter: str | None = None


class PlacedOrder(OrderOut):
    wait_minutes: int


class StatusChange(BaseModel):
    status: OrderStatus
    reason: str = Field(default="", max_length=140)


class StationReady(BaseModel):
    station: str = Field(min_length=1, max_length=30)


class StationIn(BaseModel):
    station: str = Field(default="", max_length=30)


class TableIn(BaseModel):
    label: str = Field(min_length=1, max_length=20)
    area: str = Field(default="", max_length=30)


class TableArea(BaseModel):
    area: str = Field(default="", max_length=30)


class TableOut(BaseModel):
    id: UUID
    label: str
    area: str = ""
    qr_token: str
    pin: str | None
    card_pin: str | None = None


class StaffIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    login: str = Field(min_length=2, max_length=30, pattern=r"^[a-z0-9._-]+$")
    pin: str = Field(pattern=r"^\d{6}$")
    role: Literal["kitchen", "waiter"] = "kitchen"


class ProfileEdit(BaseModel):
    field: str
    old: str
    new: str
    at: datetime


class StaffOut(BaseModel):
    id: UUID
    name: str
    login: str
    role: str
    phone: str = ""
    changes: list[ProfileEdit] = []
