from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Identified


class GamePlayer(Identified, Base):
    __tablename__ = "game_player"
    __table_args__ = (UniqueConstraint("session_id"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    nickname: Mapped[str]


class GameRound(Identified, Base):
    __tablename__ = "game_round"

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    item_id: Mapped[UUID] = mapped_column(ForeignKey("menu_item.id"))


class GameGuess(Identified, Base):
    __tablename__ = "game_guess"
    __table_args__ = (UniqueConstraint("round_id", "session_id"),)

    restaurant_id: Mapped[UUID] = mapped_column(ForeignKey("restaurant.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("table_session.id"), index=True)
    round_id: Mapped[UUID] = mapped_column(ForeignKey("game_round.id"), index=True)
    points: Mapped[int]
