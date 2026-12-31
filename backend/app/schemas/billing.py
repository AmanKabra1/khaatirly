from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

Method = Literal["upi", "cash", "card"]


class BillLine(BaseModel):
    name: str
    qty: int
    amount_paise: int


class BillOut(BaseModel):
    id: UUID
    number: str
    created_at: datetime
    status: str
    method: str | None
    table: str
    restaurant_name: str
    document: str
    gstin: str | None
    lines: list[BillLine]
    subtotal_paise: int
    discount_paise: int
    discount_percent: int
    gst_rate: int
    cgst_paise: int
    sgst_paise: int
    total_paise: int
    upi_link: str | None = None


class PayWith(BaseModel):
    method: Method


class BillingSettings(BaseModel):
    gst_type: Literal["regular", "composition", "unregistered"]
    gst_rate: Literal[5, 18]
    gstin: str = Field(default="", max_length=15)
    upi_id: str = Field(default="", max_length=80, pattern=r"^([\w.\-]+@[\w.\-]+)?$")
    discount_percent: int = Field(ge=0, le=100)
    discount_min_paise: int = Field(ge=0, le=10_000_000)
    games_on: bool


class ManualBill(BaseModel):
    table_id: UUID
    discount_percent: int = Field(ge=0, le=100)
