"""Gives orders and bell calls to waiters who are on duty and have room for more."""

import secrets
from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.models import DiningTable, Order, Restaurant, ServiceRequest, Staff, TableSession
from app.repositories import billing as bill_repo
from app.repositories import ordering as order_repo
from app.schemas.floor import Board, MyWork, ServiceSettings, Task, TaskKind, WaiterLoad
from app.services.ordering import note_step

CALLS = {
    "waiter": "Call waiter",
    "water": "Water",
    "bill": "Bring the bill",
    "cutlery": "Spoons & napkins",
    "clean": "Clean table",
    "help": "Help",
}


def _waiters(db: Session) -> list[Staff]:
    return list(db.scalars(select(Staff).where(Staff.role == "waiter").order_by(Staff.name)))


def _open_work(db: Session) -> list[tuple[Order | ServiceRequest, str]]:
    """Every unfinished order and call with its table name, oldest first."""
    rows = []
    for model, unfinished in (
        # An order the owner has not approved is nobody's work yet.
        (Order, Order.status.in_(order_repo.APPROVED)),
        (ServiceRequest, ServiceRequest.status == "open"),
    ):
        query = (
            select(model, DiningTable.label)
            .join(TableSession, TableSession.id == model.session_id)
            .join(DiningTable, DiningTable.id == TableSession.table_id)
            .where(unfinished)
        )
        rows += [(row[0], row[1]) for row in db.execute(query)]
    return sorted(rows, key=lambda row: row[0].created_at)


def _task(db: Session, row: Order | ServiceRequest, table: str) -> Task:
    is_order = isinstance(row, Order)
    bill = None
    if not is_order and row.kind == "bill":
        waiting = bill_repo.unpaid_of_session(db, row.session_id)
        bill = waiting[0] if waiting else None
    title = (
        ", ".join(f"{i.qty} × {i.name_snapshot}" for i in row.items)
        if is_order
        else CALLS[row.kind]
    )
    if bill:
        amount = f"\u20b9{bill.total_paise / 100:.2f}"
        title = {
            "upi": f"Check the UPI payment of {amount} on the guest's phone",
            "card": f"Take the card machine: {amount}",
            "cash": f"Collect {amount} cash",
        }.get(bill.method or "", f"Collect {amount}")
    return Task(
        kind="order" if is_order else "request",
        id=row.id,
        table=table,
        title=title,
        status=row.status,
        created_at=row.created_at,
        waiter_id=row.waiter_id,
        bill_id=bill.id if bill else None,
        method=bill.method if bill else None,
    )


def run(restaurant_id: UUID) -> None:
    with tenant_session(restaurant_id) as db:
        # One dispatch at a time, so two orders cannot take the same last place.
        limit = db.get_one(Restaurant, restaurant_id, with_for_update=True).orders_per_waiter
        on_duty = [w.id for w in _waiters(db) if w.availability != "off"]
        work = [row for row, _ in _open_work(db)]
        for row in work:
            if row.waiter_id and row.waiter_id not in on_duty:
                row.waiter_id = None
        load = Counter(row.waiter_id for row in work if row.waiter_id)
        for row in work:
            sitting = db.get_one(TableSession, row.session_id)
            if not row.waiter_id and sitting.waiter_id in on_duty:
                # The table keeps its waiter, even past the usual limit.
                row.waiter_id = sitting.waiter_id
                load[row.waiter_id] += 1
            if not row.waiter_id:
                room = [w for w in on_duty if load[w] < limit]
                if not room:
                    continue
                least = min(load[w] for w in room)
                row.waiter_id = secrets.choice([w for w in room if load[w] == least])
                load[row.waiter_id] += 1
            if sitting.waiter_id not in on_duty:
                sitting.waiter_id = row.waiter_id


def board(restaurant_id: UUID) -> Board:
    with tenant_session(restaurant_id) as db:
        tasks = [_task(db, row, table) for row, table in _open_work(db)]
        load = Counter(t.waiter_id for t in tasks if t.waiter_id)
        return Board(
            orders_per_waiter=db.get_one(Restaurant, restaurant_id).orders_per_waiter,
            waiters=[
                WaiterLoad(id=w.id, name=w.name, on_duty=w.availability != "off", load=load[w.id])
                for w in _waiters(db)
            ],
            tasks=tasks,
        )


def _row(db: Session, kind: TaskKind, task_id: UUID) -> Order | ServiceRequest:
    row = db.get(Order if kind == "order" else ServiceRequest, task_id, with_for_update=True)
    if not row:
        raise NotFound("That task is gone")
    return row


def assign(restaurant_id: UUID, kind: TaskKind, task_id: UUID, waiter_id: UUID | None) -> None:
    """The owner's choice. It may go past the usual limit."""
    with tenant_session(restaurant_id) as db:
        if waiter_id:
            waiter = db.get(Staff, waiter_id)
            if not waiter or waiter.role != "waiter" or waiter.availability == "off":
                raise Conflict("That waiter is not on duty")
        row = _row(db, kind, task_id)
        row.waiter_id = waiter_id
        if waiter_id:
            # The table's next orders follow the owner's choice.
            db.get_one(TableSession, row.session_id).waiter_id = waiter_id


def my_work(restaurant_id: UUID, waiter_id: UUID) -> MyWork:
    with tenant_session(restaurant_id) as db:
        return MyWork(
            on_duty=db.get_one(Staff, waiter_id).availability != "off",
            tasks=[
                _task(db, row, table) for row, table in _open_work(db) if row.waiter_id == waiter_id
            ],
        )


def set_duty(restaurant_id: UUID, waiter_id: UUID, on_duty: bool) -> None:
    with tenant_session(restaurant_id) as db:
        db.get_one(Staff, waiter_id).availability = "free" if on_duty else "off"


def finish(restaurant_id: UUID, waiter_id: UUID, kind: TaskKind, task_id: UUID) -> UUID:
    """Returns the table session, so its phones can be told."""
    with tenant_session(restaurant_id) as db:
        row = _row(db, kind, task_id)
        if row.waiter_id != waiter_id:
            raise Conflict("This task is no longer yours")
        if kind == "request":
            row.status = "done"
            row.done_by = db.get_one(Staff, waiter_id).name
            row.done_at = datetime.now(UTC)
        elif row.status == "ready":
            row.status = "served"
            note_step(db, row, "served", waiter_id)
        else:
            raise Conflict("The kitchen has not finished this yet")
        return row.session_id


def settings(restaurant_id: UUID) -> ServiceSettings:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        return ServiceSettings(
            self_start=row.self_start,
            orders_per_waiter=row.orders_per_waiter,
            approve_orders=row.approve_orders,
        )


def save_settings(restaurant_id: UUID, data: ServiceSettings) -> ServiceSettings:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        row.self_start = data.self_start
        row.orders_per_waiter = data.orders_per_waiter
        if data.approve_orders is not None:
            row.approve_orders = data.approve_orders
    return settings(restaurant_id)
