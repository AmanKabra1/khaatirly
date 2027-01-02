import secrets
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


def new_pin() -> str:
    return f"{secrets.randbelow(10_000):04d}"


class Restaurant(Identified, Base):
    __tablename__ = "restaurant"
    __table_args__ = (
        CheckConstraint("gst_type IN ('regular','composition','unregistered')", name="gst_type"),
        CheckConstraint("orders_per_waiter BETWEEN 1 AND 20", name="orders_per_waiter"),
        CheckConstraint("gst_rate IN (5, 18)", name="gst_rate"),
        CheckConstraint("discount_percent BETWEEN 0 AND 100", name="discount_percent"),
    )

    name: Mapped[str]
    slug: Mapped[str] = mapped_column(unique=True)
    gst_type: Mapped[str] = mapped_column(default="unregistered")
    gstin: Mapped[str | None]
    upi_id: Mapped[str | None]
    wifi_name: Mapped[str | None]
    wifi_password: Mapped[str | None]
    self_start: Mapped[bool] = mapped_column(default=True)
    # Orders wait for the owner before the kitchen sees them.
    approve_orders: Mapped[bool] = mapped_column(default=True)
    orders_per_waiter: Mapped[int] = mapped_column(default=3)
    gst_rate: Mapped[int] = mapped_column(default=5)
    discount_percent: Mapped[int] = mapped_column(default=0)
    discount_min_paise: Mapped[int] = mapped_column(default=0)
    # [{"name": "Packing", "percent": 2.0}], added to the bill after the discount.
    # Whose festivals and holidays the calendar shows.
    country: Mapped[str] = mapped_column(default="india", server_default="india")
    extra_taxes: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    games_on: Mapped[bool] = mapped_column(default=True)
    status: Mapped[str] = mapped_column(default="active")


class Staff(Identified, Base):
    __tablename__ = "staff"
    __table_args__ = (
        UniqueConstraint("restaurant_id", "login"),
        CheckConstraint("role IN ('owner','waiter','kitchen')", name="role"),
        CheckConstraint("availability IN ('free','busy','off')", name="availability"),
        Index(
            "uq_staff_owner_login", "login", unique=True, postgresql_where=text("role = 'owner'")
        ),
    )

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    role: Mapped[str]
    name: Mapped[str]
    login: Mapped[str]
    phone: Mapped[str] = mapped_column(default="", server_default="")
    # What this person changed in their own profile, newest last, for the owner to see.
    changes: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )
    secret_hash: Mapped[str]
    availability: Mapped[str] = mapped_column(default="off")


class DiningTable(Identified, Base):
    __tablename__ = "dining_table"
    __table_args__ = (UniqueConstraint("restaurant_id", "label"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    label: Mapped[str]
    # Floor, rooftop, garden and so on. Empty when the place has only one.
    area: Mapped[str] = mapped_column(default="", server_default="")
    qr_token: Mapped[str] = mapped_column(unique=True)
    # Printed on the table card. Used when guests may start on their own.
    pin: Mapped[str] = mapped_column(default=new_pin)
