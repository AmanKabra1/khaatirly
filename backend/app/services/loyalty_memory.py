"""Recognising a phone that has ordered here before."""

import hashlib
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Visitor
from app.repositories import loyalty as repo


def digest(restaurant_id: UUID, key: str) -> str:
    # Salted per restaurant, so two restaurants cannot match up the same phone.
    return hashlib.sha256(f"{restaurant_id}:{key}".encode()).hexdigest()


def visitor_for(db: Session, restaurant_id: UUID, key: str) -> Visitor:
    """Finds or adds this phone."""
    wanted = digest(restaurant_id, key)
    visitor = repo.visitor_by_digest(db, wanted)
    if not visitor:
        visitor = Visitor(restaurant_id=restaurant_id, digest=wanted)
        db.add(visitor)
        db.flush()
    return visitor
