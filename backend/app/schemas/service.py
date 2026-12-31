from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

RequestKind = Literal["waiter", "water", "bill", "cutlery", "clean", "help"]


class RequestIn(BaseModel):
    kind: RequestKind


class RequestOut(BaseModel):
    id: UUID
    kind: RequestKind
    created_at: datetime
    table: str | None = None
    waiter: str | None = None


class Wifi(BaseModel):
    wifi_name: str = Field(default="", max_length=64)
    wifi_password: str = Field(default="", max_length=64)
