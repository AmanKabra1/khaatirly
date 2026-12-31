from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Bill, DiningTable, TableSession


def live_bill(db: Session, session_id: UUID) -> Bill | None:
    return db.scalar(select(Bill).where(Bill.session_id == session_id, Bill.status != "void"))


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
