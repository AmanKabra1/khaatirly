from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import String

from app.models.base import Base, Identified


class Category(Identified, Base):
    __tablename__ = "category"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    name: Mapped[str]
    position: Mapped[int] = mapped_column(default=0)
    # Which kitchen counter cooks this. Empty means any.
    station: Mapped[str] = mapped_column(default="")
    archived: Mapped[bool] = mapped_column(default=False)


class MenuItem(Identified, Base):
    __tablename__ = "menu_item"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    category_id: Mapped[UUID] = mapped_column(ForeignKey("category.id"), index=True)
    name: Mapped[str]
    description: Mapped[str] = mapped_column(default="")
    price_paise: Mapped[int]
    diet: Mapped[str] = mapped_column(default="veg")
    allergens: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    options: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    sold_out: Mapped[bool] = mapped_column(default=False)
    archived: Mapped[bool] = mapped_column(default=False)
