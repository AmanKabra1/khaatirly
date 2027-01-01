from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class OfferIn(BaseModel):
    title: str = Field(min_length=1, max_length=60)
    details: str = Field(default="", max_length=200)
    kind: Literal["offer", "gift"] = "offer"
    from_visit: int = Field(default=1, ge=1, le=100)
    active: bool = True
    min_order_paise: int = Field(default=0, ge=0, le=10_000_000)


class OfferOut(OfferIn):
    id: UUID


class Phone(BaseModel):
    visitor: str = Field(min_length=16, max_length=64, pattern=r"^[0-9a-f]+$")


class GuestOffer(BaseModel):
    id: UUID
    title: str
    details: str
    kind: Literal["offer", "gift"]
    from_visit: int
    visits_left: int
    gift: Literal["waiting", "given"] | None = None
    min_order_paise: int = 0
    blocked: Literal["order_first", "table_taken", "min_order"] | None = None


class LastDish(BaseModel):
    item_id: UUID
    name: str
    qty: int


class Welcome(BaseModel):
    visit: int
    last_order: list[LastDish]
    offers: list[GuestOffer]


class GiftDue(BaseModel):
    id: UUID
    table: str
    title: str
