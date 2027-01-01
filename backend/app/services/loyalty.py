"""Offers and gifts set by the owner, and welcoming a phone that has been here before."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.core.security import RateLimit
from app.models import GiftClaim, Offer, Visitor
from app.repositories import loyalty as repo
from app.repositories import ordering as order_repo
from app.schemas.loyalty import GiftDue, GuestOffer, LastDish, OfferIn, OfferOut, Welcome
from app.services.billing import IST
from app.services.loyalty_memory import digest as _digest
from app.services.ordering import require_open_session

welcomes = RateLimit(tries=30, seconds=60)


def _out(row: Offer) -> OfferOut:
    return OfferOut.model_validate(row, from_attributes=True)


def list_offers(restaurant_id: UUID) -> list[OfferOut]:
    with tenant_session(restaurant_id) as db:
        return [_out(row) for row in repo.offers(db)]


def save_offer(restaurant_id: UUID, data: OfferIn, offer_id: UUID | None = None) -> OfferOut:
    with tenant_session(restaurant_id) as db:
        if offer_id:
            row = db.get(Offer, offer_id)
            if not row:
                raise NotFound("Offer not found")
        else:
            row = Offer(restaurant_id=restaurant_id)
            db.add(row)
        for key, value in data.model_dump().items():
            setattr(row, key, value)
        db.flush()
        return _out(row)


def delete_offer(restaurant_id: UUID, offer_id: UUID) -> None:
    with tenant_session(restaurant_id) as db:
        row = db.get(Offer, offer_id)
        if not row:
            raise NotFound("Offer not found")
        db.delete(row)


def _visit_number(past: list[tuple[UUID, datetime]]) -> int:
    """Today counts once, however many times the phone sits down."""
    today = datetime.now(IST).date()
    return len({paid.astimezone(IST).date() for _, paid in past} - {today}) + 1


def _blocked(db: Session, row: Offer, visitor: Visitor | None, session_id: UUID) -> str | None:
    """Why this gift cannot be asked for right now."""
    if not visitor or not repo.has_ordered(db, visitor.id, session_id):
        return "order_first"
    if repo.table_has_gift(db, session_id):
        return "table_taken"
    if repo.table_order_paise(db, session_id) < row.min_order_paise:
        return "min_order"
    return None


def _welcome(db: Session, visitor: Visitor | None, session_id: UUID) -> Welcome:
    # A phone that has only looked at the menu is not saved, so it is on its first visit.
    past = repo.paid_visits(db, visitor.id, session_id) if visitor else []
    visit = _visit_number(past)
    last: dict[UUID, LastDish] = {}
    for order in order_repo.orders_of_session(db, past[0][0]) if past else []:
        if order.status == "cancelled" or order.visitor_id != visitor.id:
            continue
        for line in order.items:
            dish = last.setdefault(
                line.menu_item_id,
                LastDish(item_id=line.menu_item_id, name=line.name_snapshot, qty=0),
            )
            dish.qty += line.qty
    claims = repo.claims_of(db, visitor.id) if visitor else {}
    offers = []
    for row in repo.offers(db, only_active=True):
        claim = claims.get(row.id)
        visits_left = max(row.from_visit - visit, 0)
        blocked = None
        if row.kind == "gift" and not claim and not visits_left:
            blocked = _blocked(db, row, visitor, session_id)
        offers.append(
            GuestOffer(
                id=row.id,
                title=row.title,
                details=row.details,
                kind=row.kind,
                from_visit=row.from_visit,
                min_order_paise=row.min_order_paise,
                visits_left=visits_left,
                gift=None if not claim else ("given" if claim.given else "waiting"),
                blocked=blocked,
            )
        )
    return Welcome(visit=visit, last_order=list(last.values()), offers=offers)


def welcome(restaurant_id: UUID, session_id: UUID, key: str) -> Welcome:
    welcomes.check(str(session_id))
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        visitor = repo.visitor_by_digest(db, _digest(restaurant_id, key))
        return _welcome(db, visitor, session_id)


WHY_NOT = {
    "order_first": "Order from this phone first, then ask for your gift",
    "table_taken": "This table already has a gift for this visit",
    "min_order": "Your table's order is below the amount for this gift",
}


def claim_gift(restaurant_id: UUID, session_id: UUID, key: str, offer_id: UUID) -> Welcome:
    welcomes.check(str(session_id))
    with tenant_session(restaurant_id) as db:
        # Locks the sitting, so two phones cannot both take the table's gift.
        require_open_session(db, session_id)
        visitor = repo.visitor_by_digest(db, _digest(restaurant_id, key))
        offer = db.get(Offer, offer_id)
        if not offer or not offer.active or offer.kind != "gift":
            raise NotFound("This gift is no longer offered")
        if not visitor or offer.id not in repo.claims_of(db, visitor.id):
            past = repo.paid_visits(db, visitor.id, session_id) if visitor else []
            if _visit_number(past) < offer.from_visit:
                raise Conflict("This gift needs more visits")
            blocked = _blocked(db, offer, visitor, session_id)
            if blocked:
                raise Conflict(WHY_NOT[blocked])
            db.add(
                GiftClaim(
                    restaurant_id=restaurant_id,
                    offer_id=offer.id,
                    visitor_id=visitor.id,
                    session_id=session_id,
                )
            )
            db.flush()
        return _welcome(db, visitor, session_id)


def forget(restaurant_id: UUID, session_id: UUID, key: str) -> None:
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        visitor = repo.visitor_by_digest(db, _digest(restaurant_id, key))
        if visitor:
            db.delete(visitor)


def gifts_due(restaurant_id: UUID) -> list[GiftDue]:
    with tenant_session(restaurant_id) as db:
        return [GiftDue(id=i, table=t, title=title) for i, t, title in repo.gifts_due(db)]


def gift_given(restaurant_id: UUID, claim_id: UUID) -> UUID:
    with tenant_session(restaurant_id) as db:
        claim = db.get(GiftClaim, claim_id)
        if not claim:
            raise NotFound("Gift not found")
        claim.given = True
        return claim.session_id
