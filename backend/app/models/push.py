from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


class PushSubscription(Identified, Base):
    """A phone or computer that wants to be told, even when the app is closed."""

    __tablename__ = "push_subscription"
    __table_args__ = (UniqueConstraint("restaurant_id", "endpoint"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    staff_id: Mapped[UUID] = mapped_column(ForeignKey("staff.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str]
    p256dh: Mapped[str]
    auth: Mapped[str]
