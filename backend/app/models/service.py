from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, Identified
from app.models.tenant import Staff


class ServiceRequest(Identified, Base):
    __tablename__ = "service_request"
    __table_args__ = (
        Index(
            "uq_service_request_one_open",
            "session_id",
            "kind",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
    )

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    kind: Mapped[str]
    status: Mapped[str] = mapped_column(default="open")
    done_by: Mapped[str | None]
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    waiter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("staff.id", ondelete="SET NULL"), index=True
    )
    waiter: Mapped[Staff | None] = relationship(lazy="selectin")
