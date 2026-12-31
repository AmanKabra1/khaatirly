from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


class Offer(Identified, Base):
    __tablename__ = "offer"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    title: Mapped[str]
    details: Mapped[str] = mapped_column(default="")
    kind: Mapped[str]
    from_visit: Mapped[int] = mapped_column(default=1)
    active: Mapped[bool] = mapped_column(default=True)


class Visitor(Identified, Base):
    __tablename__ = "visitor"
    __table_args__ = (UniqueConstraint("digest", name="uq_visitor_digest"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    digest: Mapped[str]


class Visit(Identified, Base):
    __tablename__ = "visit"
    __table_args__ = (UniqueConstraint("visitor_id", "session_id", name="uq_visit_visitor_id"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    visitor_id: Mapped[UUID] = mapped_column(
        ForeignKey("visitor.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)


class GiftClaim(Identified, Base):
    __tablename__ = "gift_claim"
    __table_args__ = (UniqueConstraint("offer_id", "visitor_id", name="uq_gift_claim_offer_id"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    offer_id: Mapped[UUID] = mapped_column(ForeignKey("offer.id", ondelete="CASCADE"), index=True)
    visitor_id: Mapped[UUID] = mapped_column(
        ForeignKey("visitor.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    given: Mapped[bool] = mapped_column(default=False)
