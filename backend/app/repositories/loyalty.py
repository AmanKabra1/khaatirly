from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import (
    Bill,
    DiningTable,
    GiftClaim,
    Offer,
    Order,
    OrderItem,
    TableSession,
    Visitor,
)


def offers(db: Session, only_active: bool = False) -> list[Offer]:
    query = select(Offer).order_by(Offer.from_visit, Offer.created_at)
    if only_active:
        query = query.where(Offer.active)
    return list(db.scalars(query))


def visitor_by_digest(db: Session, digest: str) -> Visitor | None:
    return db.scalar(select(Visitor).where(Visitor.digest == digest))


def paid_visits(db: Session, visitor_id: UUID, current: UUID) -> list[tuple[UUID, datetime]]:
    """Earlier sittings where this phone ordered and the bill was paid, newest first."""
    query = (
        select(Order.session_id, func.max(Bill.paid_at))
        .join(Bill, (Bill.session_id == Order.session_id) & (Bill.status == "paid"))
        .where(
            Order.visitor_id == visitor_id,
            Order.status != "cancelled",
            Order.session_id != current,
        )
        .group_by(Order.session_id)
        .order_by(func.max(Bill.paid_at).desc())
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def has_ordered(db: Session, visitor_id: UUID, session_id: UUID) -> bool:
    query = select(Order.id).where(
        Order.session_id == session_id,
        Order.visitor_id == visitor_id,
        Order.status != "cancelled",
    )
    return db.scalar(query.limit(1)) is not None


def table_order_paise(db: Session, session_id: UUID) -> int:
    query = (
        select(func.coalesce(func.sum(OrderItem.price_snapshot * OrderItem.qty), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.session_id == session_id, Order.status != "cancelled")
    )
    return db.scalar(query)


def table_has_gift(db: Session, session_id: UUID) -> bool:
    query = select(GiftClaim.id).where(GiftClaim.session_id == session_id)
    return db.scalar(query.limit(1)) is not None


def claims_of(db: Session, visitor_id: UUID) -> dict[UUID, GiftClaim]:
    query = select(GiftClaim).where(GiftClaim.visitor_id == visitor_id)
    return {claim.offer_id: claim for claim in db.scalars(query)}


def gifts_due(db: Session) -> list[tuple[UUID, str, str]]:
    query = (
        select(GiftClaim.id, DiningTable.label, Offer.title)
        .join(Offer, Offer.id == GiftClaim.offer_id)
        .join(TableSession, TableSession.id == GiftClaim.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(~GiftClaim.given, TableSession.status == "open")
        .order_by(GiftClaim.created_at)
    )
    return [(row[0], row[1], row[2]) for row in db.execute(query)]


def drop_unclaimed(db: Session, session_id: UUID) -> None:
    """A gift never handed over can be asked for again next time."""
    db.execute(delete(GiftClaim).where(GiftClaim.session_id == session_id, ~GiftClaim.given))
