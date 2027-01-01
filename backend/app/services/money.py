"""What came in, what went out, who paid, and the days to prepare for."""

from calendar import monthrange
from datetime import date, datetime, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.integrations import festivals
from app.models import Bill, DiaryEvent, DiningTable, Expense, Restaurant, TableSession
from app.schemas.money import (
    BillRecord,
    DayTotal,
    EventIn,
    EventOut,
    ExpenseIn,
    ExpenseOut,
    Festival,
    MonthOut,
)
from app.services.billing import IST


def _today() -> date:
    return datetime.now(IST).date()


def _event(row: DiaryEvent) -> EventOut:
    return EventOut.model_validate(row, from_attributes=True)


def _bills(db: Session, start: datetime, end: datetime) -> list[BillRecord]:
    """Bills started or paid in the period. Cancelled drafts are left out."""
    query = (
        select(Bill, DiningTable.label)
        .join(TableSession, TableSession.id == Bill.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(
            Bill.status != "void",
            or_(
                (Bill.created_at >= start) & (Bill.created_at < end),
                (Bill.paid_at >= start) & (Bill.paid_at < end),
            ),
        )
        .order_by(func.coalesce(Bill.paid_at, Bill.created_at).desc())
    )
    return [
        BillRecord(
            id=bill.id,
            number=f"{bill.financial_year}/{bill.number:04d}",
            table=table,
            status=bill.status,
            method=bill.method,
            total_paise=bill.total_paise,
            payer=bill.details.get("payer"),
            started_by=bill.started_by,
            started_at=bill.created_at,
            received_by=bill.received_by,
            paid_at=bill.paid_at,
        )
        for bill, table in db.execute(query)
    ]


def month(restaurant_id: UUID, wanted: str | None) -> MonthOut:
    first = date.fromisoformat(f"{wanted}-01") if wanted else _today().replace(day=1)
    after = first + timedelta(days=monthrange(first.year, first.month)[1])
    start = datetime(first.year, first.month, 1, tzinfo=IST)
    end = datetime(after.year, after.month, 1, tzinfo=IST)
    with tenant_session(restaurant_id) as db:
        country = db.get_one(Restaurant, restaurant_id).country
        bills = _bills(db, start, end)
        expenses = [
            ExpenseOut.model_validate(row, from_attributes=True)
            for row in db.scalars(
                select(Expense)
                .where(Expense.day >= first, Expense.day < after)
                .order_by(Expense.day.desc(), Expense.created_at.desc())
            )
        ]
        events = [
            _event(row)
            for row in db.scalars(
                select(DiaryEvent)
                .where(DiaryEvent.day >= first, DiaryEvent.day < after)
                .order_by(DiaryEvent.day, DiaryEvent.created_at)
            )
        ]
    income: dict[date, int] = {}
    spend: dict[date, int] = {}
    for bill in bills:
        if bill.paid_at and start <= bill.paid_at < end:
            day = bill.paid_at.astimezone(IST).date()
            income[day] = income.get(day, 0) + bill.total_paise
    for expense in expenses:
        spend[expense.day] = spend.get(expense.day, 0) + expense.amount_paise
    return MonthOut(
        month=f"{first:%Y-%m}",
        today=_today(),
        income_paise=sum(income.values()),
        spend_paise=sum(spend.values()),
        days=[
            DayTotal(day=d, income_paise=income.get(d, 0), spend_paise=spend.get(d, 0))
            for d in sorted(income.keys() | spend.keys())
        ],
        bills=bills,
        expenses=expenses,
        events=events,
        country=country,
        festivals=[
            Festival(day=day, name=name)
            for day, name in festivals.between(country, first, after - timedelta(days=1))
        ],
    )


def set_country(restaurant_id: UUID, country: str) -> None:
    with tenant_session(restaurant_id) as db:
        db.get_one(Restaurant, restaurant_id).country = country


def add_expense(restaurant_id: UUID, data: ExpenseIn) -> ExpenseOut:
    with tenant_session(restaurant_id) as db:
        row = Expense(restaurant_id=restaurant_id, **data.model_dump())
        db.add(row)
        db.flush()
        return ExpenseOut.model_validate(row, from_attributes=True)


def add_event(restaurant_id: UUID, data: EventIn) -> EventOut:
    with tenant_session(restaurant_id) as db:
        # Locked, so two people cannot book the same full day at once.
        db.get_one(Restaurant, restaurant_id, with_for_update=True)
        if data.kind == "booking" and data.full_day:
            taken = db.scalar(
                select(DiaryEvent).where(
                    DiaryEvent.day == data.day,
                    DiaryEvent.kind == "booking",
                    DiaryEvent.full_day,
                )
            )
            if taken:
                raise Conflict(f"That day is already booked: {taken.title}")
        row = DiaryEvent(restaurant_id=restaurant_id, **data.model_dump())
        db.add(row)
        db.flush()
        return _event(row)


def remove(restaurant_id: UUID, model: type[Expense] | type[DiaryEvent], row_id: UUID) -> None:
    with tenant_session(restaurant_id) as db:
        row = db.get(model, row_id)
        if not row:
            raise NotFound("Already removed")
        db.delete(row)


def coming_up(restaurant_id: UUID) -> list[EventOut]:
    """Today and the next seven days, for the kitchen to prepare."""
    today = _today()
    last = today + timedelta(days=7)
    with tenant_session(restaurant_id) as db:
        country = db.get_one(Restaurant, restaurant_id).country
        query = (
            select(DiaryEvent)
            .where(DiaryEvent.day >= today, DiaryEvent.day <= last)
            .order_by(DiaryEvent.day)
        )
        ours = [_event(row) for row in db.scalars(query)]
    named = [
        EventOut(id=uuid5(NAMESPACE_URL, f"{day}{name}"), day=day, title=name, kind="festival")
        for day, name in festivals.between(country, today, last)
    ]
    return sorted(ours + named, key=lambda event: event.day)
