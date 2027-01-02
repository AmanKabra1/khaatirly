"""What the staff are doing now and what happened today. The owner only watches."""

from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.models import Bill, DiningTable, Order, ServiceRequest, Staff, TableSession
from app.schemas.activity import Activity, Happening, Person
from app.services import dispatch

IST = timezone(timedelta(hours=5, minutes=30))
SHOWN = 80
STEPS = {
    "placed": "Order approved",
    "accepted": "Kitchen accepted the order",
    "cooking": "Cooking started",
    "ready": "Food ready to serve",
    "served": "Food served",
    "cancelled": "Order cancelled",
}


def _rows(db: Session, model, where):
    """Rows of one kind with their table name."""
    query = (
        select(model, DiningTable.label)
        .join(TableSession, TableSession.id == model.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(where)
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def _happenings(db: Session, since: datetime) -> list[Happening]:
    found: list[Happening] = []
    for sitting, table in [
        (row[0], row[1])
        for row in db.execute(
            select(TableSession, DiningTable.label)
            .join(DiningTable, DiningTable.id == TableSession.table_id)
            .where(TableSession.created_at >= since)
        )
    ]:
        found.append(Happening(at=sitting.created_at, table=table, what="Guests sat down"))
    for order, table in _rows(db, Order, Order.created_at >= since):
        dishes = ", ".join(f"{i.qty} \u00d7 {i.name_snapshot}" for i in order.items)
        found.append(Happening(at=order.created_at, table=table, what=f"Ordered {dishes}"))
        found += [
            Happening(at=s["at"], table=table, what=STEPS[s["status"]], by=s["by"])
            for s in order.steps
            if s["status"] in STEPS
        ]
    for request, table in _rows(db, ServiceRequest, ServiceRequest.created_at >= since):
        asked = dispatch.CALLS[request.kind]
        found.append(Happening(at=request.created_at, table=table, what=f"Asked: {asked}"))
        if request.done_at:
            found.append(
                Happening(
                    at=request.done_at, table=table, what=f"Answered: {asked}", by=request.done_by
                )
            )
    for bill, table in _rows(db, Bill, or_(Bill.created_at >= since, Bill.paid_at >= since)):
        amount = f"\u20b9{bill.total_paise / 100:.2f}"
        if bill.status != "void":
            found.append(Happening(at=bill.created_at, table=table, what=f"Bill made {amount}"))
        if bill.paid_at:
            found.append(
                Happening(
                    at=bill.paid_at,
                    table=table,
                    what=f"Paid {amount} by {(bill.method or '').upper()}",
                    by=bill.received_by,
                )
            )
    return sorted(found, key=lambda h: h.at, reverse=True)


def today(restaurant_id: UUID) -> Activity:
    midnight = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    since = midnight.astimezone(UTC)
    board = dispatch.board(restaurant_id)
    with tenant_session(restaurant_id) as db:
        happenings = _happenings(db, since)
        members = db.scalars(
            select(Staff).where(Staff.role != "owner").order_by(Staff.role, Staff.name)
        )
        on_duty = {w.id: w.on_duty for w in board.waiters}
        cooking = [
            f"Table {t.table}: {t.title}"
            for t in board.tasks
            if t.kind == "order" and t.status != "ready"
        ]
        staff = [
            Person(
                name=m.name,
                role=m.role,
                on_duty=on_duty.get(m.id),
                now=cooking
                if m.role == "kitchen"
                else [f"Table {t.table}: {t.title}" for t in board.tasks if t.waiter_id == m.id],
                done_today=sum(h.by == m.name for h in happenings),
            )
            for m in members
        ]
    return Activity(staff=staff, happenings=happenings[:SHOWN])
