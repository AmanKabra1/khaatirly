from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


class Bill(Identified, Base):
    """Never edited once issued, apart from being paid or voided."""

    __tablename__ = "bill"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "financial_year", "number"),
        CheckConstraint("status IN ('unpaid','paid','void')", name="status"),
        CheckConstraint("method IN ('upi','cash','card')", name="method"),
        Index(
            "uq_bill_one_unpaid",
            "session_id",
            unique=True,
            postgresql_where=text("status = 'unpaid'"),
        ),
    )

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    financial_year: Mapped[str]
    number: Mapped[int]
    status: Mapped[str] = mapped_column(default="unpaid")
    method: Mapped[str | None]
    details: Mapped[dict] = mapped_column(JSONB)
    total_paise: Mapped[int]
    started_by: Mapped[str] = mapped_column(default="Guest", server_default="Guest")
    received_by: Mapped[str | None]
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
