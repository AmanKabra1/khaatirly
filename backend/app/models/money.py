from datetime import date
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, false
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


class Expense(Identified, Base):
    __tablename__ = "expense"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="amount"),
        Index("ix_expense_day", "restaurant_id", "day"),
    )

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    day: Mapped[date]
    title: Mapped[str]
    kind: Mapped[str]
    amount_paise: Mapped[int]


class DiaryEvent(Identified, Base):
    """A booking, a festival or any other day the staff should prepare for."""

    __tablename__ = "diary_event"
    __table_args__ = (Index("ix_diary_event_day", "restaurant_id", "day"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    day: Mapped[date]
    title: Mapped[str]
    kind: Mapped[str]
    full_day: Mapped[bool] = mapped_column(default=False, server_default=false())
    guests: Mapped[int | None]
    staff_note: Mapped[str] = mapped_column(default="", server_default="")
    food_note: Mapped[str] = mapped_column(default="", server_default="")
