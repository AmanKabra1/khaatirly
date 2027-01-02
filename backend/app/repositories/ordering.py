from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import DiningTable, Order, TableSession

APPROVED = ("placed", "accepted", "cooking", "ready")
# Not finished, including orders still waiting for the owner.
ACTIVE = ("pending", *APPROVED)


def tables_with_sessions(db: Session) -> list[tuple[DiningTable, TableSession | None]]:
    query = (
        select(DiningTable, TableSession)
        .outerjoin(
            TableSession,
            (TableSession.table_id == DiningTable.id) & (TableSession.status != "closed"),
        )
        .order_by(func.length(DiningTable.label), DiningTable.label)
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def table_by_qr(db: Session, qr_token: str) -> DiningTable | None:
    return db.scalar(select(DiningTable).where(DiningTable.qr_token == qr_token))


def live_session_for_table(db: Session, table_id: UUID) -> TableSession | None:
    return db.scalar(
        select(TableSession)
        .where(TableSession.table_id == table_id, TableSession.status != "closed")
        .with_for_update()
    )


def order_by_key(db: Session, session_id: UUID, key: str) -> Order | None:
    return db.scalar(
        select(Order).where(Order.session_id == session_id, Order.idempotency_key == key)
    )


def orders_of_session(db: Session, session_id: UUID) -> list[Order]:
    query = select(Order).where(Order.session_id == session_id).order_by(Order.created_at)
    return list(db.scalars(query))


def open_orders(db: Session, statuses: tuple[str, ...]) -> list[tuple[Order, str]]:
    query = (
        select(Order, DiningTable.label)
        .join(TableSession, TableSession.id == Order.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(Order.status.in_(statuses))
        .order_by(Order.created_at)
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def active_order_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Order).where(Order.status.in_(ACTIVE))) or 0


def move_order(db: Session, order_id: UUID, expected: str, new: str, reason: str | None) -> bool:
    """One conditional update, so two screens cannot both move the same ticket."""
    result = db.execute(
        update(Order)
        .where(Order.id == order_id, Order.status == expected)
        .values(status=new, cancel_reason=reason)
    )
    return result.rowcount == 1
