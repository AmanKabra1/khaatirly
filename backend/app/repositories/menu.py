from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, MenuItem


def categories(db: Session) -> list[Category]:
    query = select(Category).where(~Category.archived)
    return list(db.scalars(query.order_by(Category.position, Category.name)))


def items(db: Session) -> list[MenuItem]:
    query = select(MenuItem).where(~MenuItem.archived).order_by(MenuItem.name)
    return list(db.scalars(query))


def stations_by_item(db: Session) -> dict[UUID, str]:
    rows = db.execute(
        select(MenuItem.id, Category.station).join(Category, Category.id == MenuItem.category_id)
    )
    return {item_id: station for item_id, station in rows}


def items_by_id(db: Session, ids: set[UUID]) -> dict[UUID, MenuItem]:
    query = select(MenuItem).where(MenuItem.id.in_(ids), ~MenuItem.archived)
    return {item.id: item for item in db.scalars(query)}
