"""What the owner adds, edits and removes."""

import secrets
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.models import (
    Category,
    DiningTable,
    MenuItem,
    Restaurant,
    Staff,
    TableSession,
)
from app.models.tenant import new_pin
from app.repositories import billing as bill_repo
from app.repositories import loyalty as loyalty_repo
from app.repositories import menu as menu_repo
from app.repositories import ordering as order_repo
from app.repositories import service as service_repo
from app.repositories import staff as staff_repo
from app.schemas.menu import CategoryIn, CategoryOut, ItemIn, ItemOut, Menu
from app.schemas.ordering import StaffIn, StaffOut, TableOut


def _found(db: Session, model, key: UUID):
    row = db.get(model, key)
    if row is None:
        raise NotFound("Not found")
    return row


def menu(restaurant_id: UUID) -> Menu:
    with tenant_session(restaurant_id) as db:
        return Menu(
            restaurant_name=db.get_one(Restaurant, restaurant_id).name,
            categories=[CategoryOut.model_validate(c) for c in menu_repo.categories(db)],
            items=[ItemOut.model_validate(i) for i in menu_repo.items(db)],
        )


def save_category(restaurant_id: UUID, data: CategoryIn, key: UUID | None = None) -> CategoryOut:
    with tenant_session(restaurant_id) as db:
        row = _found(db, Category, key) if key else Category(restaurant_id=restaurant_id)
        row.name, row.position = data.name, data.position
        db.add(row)
        db.flush()
        return CategoryOut.model_validate(row)


def set_station(restaurant_id: UUID, key: UUID, station: str) -> None:
    with tenant_session(restaurant_id) as db:
        _found(db, Category, key).station = station.strip()


def delete_category(restaurant_id: UUID, key: UUID) -> None:
    """Hidden rather than removed: old orders still point at its deleted items."""
    with tenant_session(restaurant_id) as db:
        category = _found(db, Category, key)
        if any(item.category_id == key for item in menu_repo.items(db)):
            raise Conflict("Move or delete the items in this category first")
        category.archived = True


def save_item(restaurant_id: UUID, data: ItemIn, key: UUID | None = None) -> ItemOut:
    with tenant_session(restaurant_id) as db:
        # Foreign keys ignore row-level security, so check the category is ours.
        if _found(db, Category, data.category_id).archived:
            raise NotFound("Not found")
        row = _found(db, MenuItem, key) if key else MenuItem(restaurant_id=restaurant_id)
        for field, value in data.model_dump().items():
            setattr(row, field, value)
        db.add(row)
        db.flush()
        return ItemOut.model_validate(row)


def delete_item(restaurant_id: UUID, key: UUID) -> None:
    """Old orders still point at the item, so it is hidden, not removed."""
    with tenant_session(restaurant_id) as db:
        _found(db, MenuItem, key).archived = True


def tables(restaurant_id: UUID) -> list[TableOut]:
    with tenant_session(restaurant_id) as db:
        printed = db.get_one(Restaurant, restaurant_id).self_start
        return [
            TableOut(
                id=t.id,
                label=t.label,
                area=t.area,
                qr_token=t.qr_token,
                pin=s.pin if s else None,
                card_pin=t.pin if printed else None,
            )
            for t, s in order_repo.tables_with_sessions(db)
        ]


def new_table_pin(restaurant_id: UUID, table_id: UUID) -> None:
    """For a card that was photographed or shared. The old PIN stops working."""
    with tenant_session(restaurant_id) as db:
        table = _found(db, DiningTable, table_id)
        table.pin = new_pin()
        current = order_repo.live_session_for_table(db, table_id)
        if current:
            current.pin = table.pin


def add_table(restaurant_id: UUID, label: str, area: str = "") -> TableOut:
    try:
        with tenant_session(restaurant_id) as db:
            row = DiningTable(
                restaurant_id=restaurant_id,
                label=label,
                area=area.strip(),
                qr_token=secrets.token_urlsafe(16),
            )
            db.add(row)
            db.flush()
            return TableOut(
                id=row.id, label=row.label, area=row.area, qr_token=row.qr_token, pin=None
            )
    except IntegrityError as error:
        raise Conflict("A table with this name already exists") from error


def set_table_area(restaurant_id: UUID, table_id: UUID, area: str) -> None:
    with tenant_session(restaurant_id) as db:
        _found(db, DiningTable, table_id).area = area.strip()


def open_table(restaurant_id: UUID, table_id: UUID) -> str:
    """Returns the PIN, creating one if the table is not open yet."""
    with tenant_session(restaurant_id) as db:
        table = _found(db, DiningTable, table_id)
        current = order_repo.live_session_for_table(db, table_id)
        if current:
            current.failed_pins = 0
            return current.pin
        printed = db.get_one(Restaurant, restaurant_id).self_start
        pin = table.pin if printed else new_pin()
        db.add(TableSession(restaurant_id=restaurant_id, table_id=table_id, pin=pin))
        return pin


def close_table(restaurant_id: UUID, table_id: UUID) -> UUID | None:
    with tenant_session(restaurant_id) as db:
        current = order_repo.live_session_for_table(db, table_id)
        if not current:
            return None
        if any(o.status in order_repo.ACTIVE for o in order_repo.orders_of_session(db, current.id)):
            raise Conflict("Serve or cancel this table's orders first")
        service_repo.finish_all(db, current.id)
        loyalty_repo.drop_unclaimed(db, current.id)
        bill_repo.void_unpaid(db, current.id)
        current.status = "closed"
        return current.id


def staff_list(restaurant_id: UUID) -> list[StaffOut]:
    with tenant_session(restaurant_id) as db:
        return [
            StaffOut(
                id=s.id,
                name=s.name,
                login=s.login,
                role=s.role,
                phone=s.phone,
                changes=s.changes[::-1],
            )
            for s in db.scalars(select(Staff).where(Staff.role != "owner").order_by(Staff.name))
        ]


def add_staff(restaurant_id: UUID, data: StaffIn) -> StaffOut:
    try:
        with tenant_session(restaurant_id) as db:
            row = Staff(
                restaurant_id=restaurant_id,
                role=data.role,
                name=data.name,
                login=data.login,
                secret_hash=security.hash_secret(data.pin),
            )
            db.add(row)
            db.flush()
            return StaffOut(id=row.id, name=row.name, login=row.login, role=row.role)
    except IntegrityError as error:
        raise Conflict("This login name is already used") from error


def remove_staff(restaurant_id: UUID, key: UUID) -> None:
    with tenant_session(restaurant_id) as db:
        member = staff_repo.by_id(db, key)
        if not member or member.role == "owner":
            raise NotFound("Not found")
        db.delete(member)
