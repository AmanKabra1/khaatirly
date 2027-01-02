from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, Identified
from app.models.tenant import Staff


class TableSession(Identified, Base):
    __tablename__ = "table_session"
    __table_args__ = (
        Index(
            "uq_table_session_one_open",
            "table_id",
            unique=True,
            postgresql_where=text("status <> 'closed'"),
        ),
    )

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    table_id: Mapped[UUID] = mapped_column(ForeignKey("dining_table.id"), index=True)
    pin: Mapped[str]
    failed_pins: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(default="open")
    # Stays with the table until the bill is paid.
    waiter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("staff.id", ondelete="SET NULL"), index=True
    )


class Order(Identified, Base):
    __tablename__ = "customer_order"
    __table_args__ = (UniqueConstraint("session_id", "idempotency_key"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    status: Mapped[str] = mapped_column(default="placed")
    idempotency_key: Mapped[str]
    cancel_reason: Mapped[str | None]
    # The phone that ordered, so visits and gifts go to people who ordered.
    visitor_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("visitor.id", ondelete="SET NULL"), index=True
    )
    bill_id: Mapped[UUID | None] = mapped_column(ForeignKey("bill.id"), index=True)
    waiter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("staff.id", ondelete="SET NULL"), index=True
    )
    # Who moved it and when: {status, by, at}.
    steps: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    waiter: Mapped[Staff | None] = relationship(lazy="selectin")
    items: Mapped[list["OrderItem"]] = relationship(order_by="OrderItem.position", lazy="selectin")


class OrderItem(Identified, Base):
    __tablename__ = "order_item"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    order_id: Mapped[UUID] = mapped_column(ForeignKey("customer_order.id"), index=True)
    menu_item_id: Mapped[UUID] = mapped_column(ForeignKey("menu_item.id"))
    position: Mapped[int]
    name_snapshot: Mapped[str]
    price_snapshot: Mapped[int]
    options_snapshot: Mapped[list[str]] = mapped_column(JSONB, default=list)
    qty: Mapped[int]
    note: Mapped[str] = mapped_column(default="")
    ready: Mapped[bool] = mapped_column(default=False)


class RefreshToken(Identified, Base):
    __tablename__ = "refresh_token"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    staff_id: Mapped[UUID] = mapped_column(ForeignKey("staff.id", ondelete="CASCADE"), index=True)
    digest: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
