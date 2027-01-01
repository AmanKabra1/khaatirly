from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ExpenseKind = Literal["market", "staff", "rent", "gas", "other"]
EventKind = Literal["booking", "festival", "event", "holiday"]


class ExpenseIn(BaseModel):
    day: date
    title: str = Field(min_length=1, max_length=120)
    kind: ExpenseKind = "market"
    amount_paise: int = Field(gt=0, le=1_000_000_000)


class ExpenseOut(ExpenseIn):
    id: UUID


class EventIn(BaseModel):
    day: date
    title: str = Field(min_length=1, max_length=120)
    kind: EventKind
    full_day: bool = False
    guests: int | None = Field(default=None, ge=1, le=10_000)
    staff_note: str = Field(default="", max_length=300)
    food_note: str = Field(default="", max_length=300)


class EventOut(EventIn):
    id: UUID


class BillRecord(BaseModel):
    """One line of the billing history."""

    id: UUID
    number: str
    table: str
    status: str
    method: str | None
    total_paise: int
    payer: str | None
    started_by: str
    started_at: datetime
    received_by: str | None
    paid_at: datetime | None


class DayTotal(BaseModel):
    day: date
    income_paise: int
    spend_paise: int


Country = Literal["india", "usa", "uk", "uae", "canada", "australia", "singapore"]


class Festival(BaseModel):
    day: date
    name: str


class CalendarSettings(BaseModel):
    country: Country


class MonthOut(BaseModel):
    month: str
    today: date
    income_paise: int
    spend_paise: int
    days: list[DayTotal]
    bills: list[BillRecord]
    expenses: list[ExpenseOut]
    events: list[EventOut]
    country: str
    festivals: list[Festival]
