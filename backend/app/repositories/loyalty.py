from uuid import UUID

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.models import DiningTable, GiftClaim, Offer, Order, TableSession, Visit, Visitor

_ordered = exists().where(Order.session_id == Visit.session_id, Order.status != "cancelled")


def offers(db: Session, only_active: bool = False) -> list[Offer]:
    query = select(Offer).order_by(Offer.from_visit, Offer.created_at)
    if only_active:
        query = query.where(Offer.active)
    return list(db.scalars(query))


def visitor_by_digest(db: Session, digest: str) -> Visitor | None:
    return db.scalar(select(Visitor).where(Visitor.digest == digest))


def has_visit(db: Session, visitor_id: UUID, session_id: UUID) -> bool:
    query = select(Visit.id).where(Visit.visitor_id == visitor_id, Visit.session_id == session_id)
    return db.scalar(query) is not None


def past_sessions(db: Session, visitor_id: UUID, current: UUID) -> list[UUID]:
    """Earlier sittings where something was ordered, newest first."""
    query = (
        select(Visit.session_id)
        .where(Visit.visitor_id == visitor_id, Visit.session_id != current, _ordered)
        .order_by(Visit.created_at.desc())
    )
    return list(db.scalars(query))


def has_ordered(db: Session, session_id: UUID) -> bool:
    query = select(Order.id).where(Order.session_id == session_id, Order.status != "cancelled")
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
