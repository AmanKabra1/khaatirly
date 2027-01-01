from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Bill, DiningTable, TableSession


def unpaid_of_session(db: Session, session_id: UUID) -> list[Bill]:
    query = select(Bill).where(Bill.session_id == session_id, Bill.status == "unpaid")
    return list(db.scalars(query.order_by(Bill.created_at)))


def paid_of_session(db: Session, session_id: UUID) -> list[Bill]:
    """Newest first."""
    query = select(Bill).where(Bill.session_id == session_id, Bill.status == "paid")
    return list(db.scalars(query.order_by(Bill.paid_at.desc())))


def latest(db: Session, limit: int) -> list[Bill]:
    query = select(Bill).where(Bill.status != "void").order_by(Bill.created_at.desc())
    return list(db.scalars(query.limit(limit)))


def owner_discount(db: Session, session_id: UUID) -> int | None:
    """The discount the owner last gave this table, on a bill that was not paid."""
    query = select(Bill).where(Bill.session_id == session_id, Bill.status != "paid")
    for bill in db.scalars(query.order_by(Bill.created_at.desc())):
        if bill.details.get("manual_discount"):
            return bill.details["discount_percent"]
    return None


def void_unpaid(db: Session, session_id: UUID) -> None:
    db.execute(
        update(Bill)
        .where(Bill.session_id == session_id, Bill.status == "unpaid")
        .values(status="void")
    )


def next_number(db: Session, financial_year: str) -> int:
    """The caller locks the restaurant row, so two bills cannot take one number."""
    query = select(func.max(Bill.number)).where(Bill.financial_year == financial_year)
    return (db.scalar(query) or 0) + 1


def unpaid_with_tables(db: Session) -> list[tuple[Bill, str]]:
    query = (
        select(Bill, DiningTable.label)
        .join(TableSession, TableSession.id == Bill.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(Bill.status == "unpaid")
        .order_by(Bill.created_at)
    )
    return [(row[0], row[1]) for row in db.execute(query)]
