"""Offers and gifts set by the owner, and welcoming a phone that has been here before."""

import hashlib
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.core.security import RateLimit
from app.models import GiftClaim, Offer, Visit, Visitor
from app.repositories import loyalty as repo
from app.repositories import ordering as order_repo
from app.schemas.loyalty import GiftDue, GuestOffer, LastDish, OfferIn, OfferOut, Welcome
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


def _digest(restaurant_id: UUID, key: str) -> str:
    # Salted per restaurant, so two restaurants cannot match up the same phone.
    return hashlib.sha256(f"{restaurant_id}:{key}".encode()).hexdigest()


def _visitor(db: Session, restaurant_id: UUID, session_id: UUID, key: str) -> Visitor:
    """Finds or adds this phone and notes that it sat down in this sitting."""
    digest = _digest(restaurant_id, key)
    visitor = repo.visitor_by_digest(db, digest)
    if not visitor:
        visitor = Visitor(restaurant_id=restaurant_id, digest=digest)
        db.add(visitor)
        db.flush()
    if not repo.has_visit(db, visitor.id, session_id):
        db.add(Visit(restaurant_id=restaurant_id, visitor_id=visitor.id, session_id=session_id))
        db.flush()
    return visitor


def _welcome(db: Session, visitor: Visitor, session_id: UUID) -> Welcome:
    past = repo.past_sessions(db, visitor.id, session_id)
    visit = len(past) + 1
    last: dict[UUID, LastDish] = {}
    for order in order_repo.orders_of_session(db, past[0]) if past else []:
        if order.status == "cancelled":
            continue
        for line in order.items:
            dish = last.setdefault(
                line.menu_item_id,
                LastDish(item_id=line.menu_item_id, name=line.name_snapshot, qty=0),
            )
            dish.qty += line.qty
    claims = repo.claims_of(db, visitor.id)
    offers = []
    for row in repo.offers(db, only_active=True):
        claim = claims.get(row.id)
        offers.append(
            GuestOffer(
                id=row.id,
                title=row.title,
                details=row.details,
                kind=row.kind,
                from_visit=row.from_visit,
                visits_left=max(row.from_visit - visit, 0),
                gift=None if not claim else ("given" if claim.given else "waiting"),
            )
        )
    return Welcome(visit=visit, last_order=list(last.values()), offers=offers)


def welcome(restaurant_id: UUID, session_id: UUID, key: str) -> Welcome:
    welcomes.check(str(session_id))
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        visitor = _visitor(db, restaurant_id, session_id, key)
        return _welcome(db, visitor, session_id)


def claim_gift(restaurant_id: UUID, session_id: UUID, key: str, offer_id: UUID) -> Welcome:
    welcomes.check(str(session_id))
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        visitor = _visitor(db, restaurant_id, session_id, key)
        offer = db.get(Offer, offer_id)
        if not offer or not offer.active or offer.kind != "gift":
            raise NotFound("This gift is no longer offered")
        if offer.id not in repo.claims_of(db, visitor.id):
            if len(repo.past_sessions(db, visitor.id, session_id)) + 1 < offer.from_visit:
                raise Conflict("This gift needs more visits")
            if not repo.has_ordered(db, session_id):
                raise Conflict("Order something first, then ask for your gift")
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
