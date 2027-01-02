from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

TaskKind = Literal["order", "request"]


class Task(BaseModel):
    kind: TaskKind
    id: UUID
    table: str
    title: str
    status: str
    created_at: datetime
    waiter_id: UUID | None
    # Set on a bill call, so the waiter can mark it paid.
    bill_id: UUID | None = None
    method: str | None = None


class WaiterLoad(BaseModel):
    id: UUID
    name: str
    on_duty: bool
    load: int


class Board(BaseModel):
    orders_per_waiter: int
    waiters: list[WaiterLoad]
    tasks: list[Task]


class MyWork(BaseModel):
    on_duty: bool
    tasks: list[Task]


class Duty(BaseModel):
    on_duty: bool


class Assign(BaseModel):
    kind: TaskKind
    id: UUID
    waiter_id: UUID | None


class ServiceSettings(BaseModel):
    self_start: bool
    orders_per_waiter: int = Field(ge=1, le=20)
    # Left out means unchanged.
    approve_orders: bool | None = None
