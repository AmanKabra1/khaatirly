"""Guess the Dish: tables in the same restaurant race to name a dish from clues."""

import secrets
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict
from app.models import GameGuess, GamePlayer, GameRound, MenuItem, Restaurant, TableSession
from app.repositories import menu as menu_repo
from app.repositories import ordering as order_repo
from app.schemas.game import Choice, GameState, Score
from app.services.ordering import require_open_session

GUESSING = 30
SHOWING = 8
CLUE_EVERY = 7
MIN_DISHES = 4


def clue_list(item: MenuItem, category: str) -> list[str]:
    diet = {"veg": "vegetarian", "jain": "Jain", "egg": "made with egg", "nonveg": "non-veg"}
    words = item.name.split()
    return [
        f"It is in {category}",
        f"It is {diet[item.diet]}",
        f"It costs \u20b9{item.price_paise / 100:g}",
        f"It starts with '{item.name[0].upper()}' and has {len(words)} word(s)",
    ]


def points_for(elapsed: float) -> int:
    """Guessing on fewer clues is worth more."""
    return max(4 - int(elapsed // CLUE_EVERY), 1)


def _allowed(db: Session, restaurant_id: UUID, session_id: UUID) -> None:
    require_open_session(db, session_id)
    if not db.get_one(Restaurant, restaurant_id).games_on:
        raise Conflict("Games are switched off here")
    orders = order_repo.orders_of_session(db, session_id)
    if not any(o.status != "cancelled" for o in orders):
        raise Conflict("Place an order first, then you can play")


def _age(round_: GameRound) -> float:
    return (datetime.now(UTC) - round_.created_at).total_seconds()


def _current_round(db: Session, restaurant_id: UUID, dishes: list[MenuItem]) -> GameRound:
    # The lock stops two phones from starting two rounds at once.
    db.get_one(Restaurant, restaurant_id, with_for_update=True)
    latest = db.scalar(select(GameRound).order_by(GameRound.created_at.desc()).limit(1))
    if latest and _age(latest) < GUESSING + SHOWING:
        return latest
    pick = secrets.choice([d for d in dishes if not latest or d.id != latest.item_id])
    row = GameRound(restaurant_id=restaurant_id, item_id=pick.id, created_at=datetime.now(UTC))
    db.add(row)
    db.flush()
    return row


def _scores(db: Session, session_id: UUID) -> list[Score]:
    """Only tables still seated are on the board."""
    query = (
        select(GamePlayer, func.coalesce(func.sum(GameGuess.points), 0))
        .join(TableSession, TableSession.id == GamePlayer.session_id)
        .outerjoin(GameGuess, GameGuess.session_id == GamePlayer.session_id)
        .where(TableSession.status == "open")
        .group_by(GamePlayer.id)
        .order_by(func.coalesce(func.sum(GameGuess.points), 0).desc(), GamePlayer.created_at)
    )
    return [
        Score(nickname=p.nickname, points=points, you=p.session_id == session_id)
        for p, points in db.execute(query)
    ]


def _state(db: Session, restaurant_id: UUID, session_id: UUID) -> GameState:
    player = db.scalar(select(GamePlayer).where(GamePlayer.session_id == session_id))
    if not player:
        return GameState(joined=False)
    dishes = menu_repo.items(db)
    if len(dishes) < MIN_DISHES:
        raise Conflict("The menu is too small for this game")
    round_ = _current_round(db, restaurant_id, dishes)
    age = _age(round_)
    item = db.get_one(MenuItem, round_.item_id)
    category = next((c.name for c in menu_repo.categories(db) if c.id == item.category_id), "Menu")
    guess = db.scalar(
        select(GameGuess).where(GameGuess.round_id == round_.id, GameGuess.session_id == session_id)
    )
    showing = age >= GUESSING
    return GameState(
        joined=True,
        round_id=round_.id,
        seconds_left=max(int((GUESSING + SHOWING if showing else GUESSING) - age), 0),
        clues=clue_list(item, category)[: int(age // CLUE_EVERY) + 1],
        choices=[Choice(id=d.id, name=d.name) for d in sorted(dishes, key=lambda d: d.name)],
        guessed=guess is not None,
        points_won=guess.points if guess else 0,
        answer=item.name if showing else None,
        scores=_scores(db, session_id),
    )


def state(restaurant_id: UUID, session_id: UUID) -> GameState:
    with tenant_session(restaurant_id) as db:
        _allowed(db, restaurant_id, session_id)
        return _state(db, restaurant_id, session_id)


def join(restaurant_id: UUID, session_id: UUID, nickname: str) -> GameState:
    with tenant_session(restaurant_id) as db:
        _allowed(db, restaurant_id, session_id)
        player = db.scalar(select(GamePlayer).where(GamePlayer.session_id == session_id))
        if not player:
            db.add(
                GamePlayer(
                    restaurant_id=restaurant_id, session_id=session_id, nickname=nickname.strip()
                )
            )
            db.flush()
        return _state(db, restaurant_id, session_id)


def guess(restaurant_id: UUID, session_id: UUID, round_id: UUID, item_id: UUID) -> GameState:
    """One guess per table per round."""
    with tenant_session(restaurant_id) as db:
        _allowed(db, restaurant_id, session_id)
        round_ = db.get(GameRound, round_id)
        if not round_ or _age(round_) >= GUESSING:
            raise Conflict("Time is up for that round")
        done = db.scalar(
            select(GameGuess).where(
                GameGuess.round_id == round_id, GameGuess.session_id == session_id
            )
        )
        if done:
            raise Conflict("You have already guessed this round")
        points = points_for(_age(round_)) if item_id == round_.item_id else 0
        db.add(
            GameGuess(
                restaurant_id=restaurant_id,
                session_id=session_id,
                round_id=round_id,
                points=points,
            )
        )
        db.flush()
        return _state(db, restaurant_id, session_id)
