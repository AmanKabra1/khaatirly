from datetime import UTC, datetime, timedelta
from hmac import compare_digest
from uuid import UUID

from sqlalchemy.orm import Session

from app.core import security
from app.core.db import tenant_session
from app.core.errors import Conflict, NotAllowed, NotFound, SignInFailed, TooManyTries
from app.core.security import Principal, RateLimit
from app.models import DiningTable, MenuItem, Order, OrderItem, Restaurant, Staff, TableSession
from app.repositories import billing as bill_repo
from app.repositories import menu as menu_repo
from app.repositories import ordering as order_repo
from app.repositories.lookup import restaurant_for
from app.schemas.ordering import (
    GuestSession,
    LineIn,
    LineOut,
    OrderIn,
    OrderOut,
    PlacedOrder,
)
from app.services.loyalty_memory import visitor_for

MAX_PIN_FAILURES = 10
# A table where nothing was ever ordered belongs to nobody after this long.
EMPTY_SITTING = timedelta(hours=1)
joins = RateLimit(tries=10, seconds=60)
orders_per_table = RateLimit(tries=6, seconds=60)
previews = RateLimit(tries=60, seconds=60)

NEXT: dict[str, set[str]] = {
    "pending": {"placed", "cancelled"},
    "placed": {"accepted", "cancelled"},
    "accepted": {"cooking", "cancelled"},
    "cooking": {"ready", "cancelled"},
    "ready": {"served"},
    "served": set(),
    "cancelled": set(),
}


def menu_restaurant(qr_token: str) -> UUID:
    """For looking at the menu without sitting down: no PIN, nothing saved."""
    previews.check(qr_token)
    restaurant_id = restaurant_for("qr", qr_token)
    if not restaurant_id:
        raise NotFound("This QR code is not valid")
    return restaurant_id


def _abandoned(db: Session, sitting: TableSession) -> bool:
    """Someone scanned, ordered nothing and left. The next customers start fresh."""
    old = datetime.now(UTC) - sitting.created_at > EMPTY_SITTING
    return old and not order_repo.orders_of_session(db, sitting.id)


def join_table(qr_token: str, pin: str) -> GuestSession:
    joins.check(qr_token)
    restaurant_id = restaurant_for("qr", qr_token)
    if not restaurant_id:
        raise NotFound("This QR code is not valid")
    with tenant_session(restaurant_id) as db:
        table = order_repo.table_by_qr(db, qr_token)
        restaurant = db.get_one(Restaurant, restaurant_id)
        # Lock the table, so two phones starting at once share one sitting.
        db.get_one(DiningTable, table.id, with_for_update=True)
        current = order_repo.live_session_for_table(db, table.id)
        if current and restaurant.self_start and _abandoned(db, current):
            current.status = "closed"
            db.flush()
            current = None
        if not current:
            if not restaurant.self_start:
                raise Conflict("Ask the staff to open this table")
            if not compare_digest(table.pin, pin):
                raise SignInFailed("Wrong table PIN")
            current = TableSession(restaurant_id=restaurant_id, table_id=table.id, pin=table.pin)
            db.add(current)
            db.flush()
        if current.failed_pins >= MAX_PIN_FAILURES:
            raise TooManyTries("This table is locked. Ask the staff for help")
        printed = restaurant.self_start and compare_digest(table.pin, pin)
        if compare_digest(current.pin, pin) or printed:
            principal = Principal(restaurant_id, current.id, "guest")
            return GuestSession(
                token=security.issue_token(principal),
                table=table.label,
                restaurant_name=restaurant.name,
            )
        current.failed_pins += 1
    # Raised after the block so the failure count is committed.
    raise SignInFailed("Wrong table PIN")


def require_open_session(db: Session, session_id: UUID) -> TableSession:
    current = db.get(TableSession, session_id, with_for_update=True)
    if not current or current.status != "open":
        raise SignInFailed("This table is closed. Ask the staff for a new PIN")
    return current


def price_line(item: MenuItem | None, line: LineIn) -> tuple[int, list[str]]:
    """Unit price from the database. The phone never sends prices."""
    if item is None:
        raise Conflict("An item is no longer on the menu")
    if item.sold_out:
        raise Conflict(f"{item.name} is sold out")
    available = {o["name"]: o["price_paise"] for o in item.options}
    chosen = list(dict.fromkeys(line.options))
    if any(name not in available for name in chosen):
        raise Conflict(f"An add-on for {item.name} has changed")
    return item.price_paise + sum(available[name] for name in chosen), chosen


def note_step(db: Session, order: Order, status: str, staff_id: UUID | None) -> None:
    """Kept so the owner can see who did what."""
    member = db.get(Staff, staff_id) if staff_id else None
    step = {
        "status": status,
        "by": member.name if member else None,
        "at": datetime.now(UTC).isoformat(),
    }
    order.steps = [*order.steps, step]


def order_out(
    order: Order, table: str | None = None, stations: dict[UUID, str] | None = None
) -> OrderOut:
    lines = [
        LineOut(
            name=i.name_snapshot,
            qty=i.qty,
            options=i.options_snapshot,
            note=i.note,
            unit_price_paise=i.price_snapshot,
            station=(stations or {}).get(i.menu_item_id, ""),
            ready=i.ready,
        )
        for i in order.items
    ]
    return OrderOut(
        id=order.id,
        status=order.status,
        created_at=order.created_at,
        lines=lines,
        total_paise=sum(x.unit_price_paise * x.qty for x in lines),
        cancel_reason=order.cancel_reason,
        table=table,
        waiter=order.waiter.name if order.waiter else None,
    )


def wait_minutes(active_orders: int) -> int:
    """A rough guess until real preparation times are collected."""
    return min(10 + 3 * active_orders, 60)


def place_order(restaurant_id: UUID, session_id: UUID, data: OrderIn) -> PlacedOrder:
    with tenant_session(restaurant_id) as db:
        # Locks the table session, so a double tap waits and then finds the first order.
        require_open_session(db, session_id)
        order = order_repo.order_by_key(db, session_id, data.idempotency_key)
        if not order:
            orders_per_table.check(str(session_id))
            items = menu_repo.items_by_id(db, {line.item_id for line in data.lines})
            order = Order(
                restaurant_id=restaurant_id,
                session_id=session_id,
                idempotency_key=data.idempotency_key,
                status="pending"
                if db.get_one(Restaurant, restaurant_id).approve_orders
                else "placed",
            )
            for position, line in enumerate(data.lines):
                item = items.get(line.item_id)
                price, options = price_line(item, line)
                order.items.append(
                    OrderItem(
                        restaurant_id=restaurant_id,
                        menu_item_id=item.id,
                        position=position,
                        name_snapshot=item.name,
                        price_snapshot=price,
                        options_snapshot=options,
                        qty=line.qty,
                        note=line.note.strip(),
                    )
                )
            db.add(order)
            db.flush()
            # More food means the old bill is wrong. A new one is made when asked.
            bill_repo.void_unpaid(db, session_id)
            if data.visitor:
                order.visitor_id = visitor_for(db, restaurant_id, data.visitor).id
        table = db.get_one(DiningTable, db.get_one(TableSession, session_id).table_id)
        return PlacedOrder(
            **order_out(order, table.label).model_dump(),
            wait_minutes=wait_minutes(order_repo.active_order_count(db)),
        )


def session_orders(restaurant_id: UUID, session_id: UUID) -> list[OrderOut]:
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        return [order_out(o) for o in order_repo.orders_of_session(db, session_id)]


def kitchen_orders(restaurant_id: UUID) -> list[OrderOut]:
    with tenant_session(restaurant_id) as db:
        stations = menu_repo.stations_by_item(db)
        rows = order_repo.open_orders(db, order_repo.APPROVED)
        return [order_out(o, label, stations) for o, label in rows]


def waiting_for_approval(restaurant_id: UUID) -> list[OrderOut]:
    with tenant_session(restaurant_id) as db:
        return [order_out(o, label) for o, label in order_repo.open_orders(db, ("pending",))]


def change_status(
    restaurant_id: UUID,
    order_id: UUID,
    new: str,
    reason: str,
    staff_id: UUID | None = None,
    *,
    by_owner: bool = True,
) -> UUID:
    """Returns the table session, so its phones can be told."""
    with tenant_session(restaurant_id) as db:
        order = db.get(Order, order_id)
        if not order:
            raise NotFound("Order not found")
        if order.status == "pending" and not by_owner:
            raise NotAllowed("Only the owner can approve this order")
        if new not in NEXT[order.status]:
            raise Conflict(f"An order that is {order.status} cannot become {new}")
        if new == "cancelled" and not reason.strip():
            raise Conflict("Give a reason for cancelling")
        saved_reason = reason.strip() if new == "cancelled" else None
        if not order_repo.move_order(db, order_id, order.status, new, saved_reason):
            raise Conflict("Someone else just changed this order")
        note_step(db, order, new, staff_id)
        if new == "cancelled":
            for bill in bill_repo.unpaid_of_session(db, order.session_id):
                if bill.id == order.bill_id:
                    bill.status = "void"
        return order.session_id


def station_ready(restaurant_id: UUID, order_id: UUID, station: str, staff_id: UUID) -> UUID:
    """One counter finished its dishes. The order is ready when every counter has."""
    with tenant_session(restaurant_id) as db:
        # Locked, so two counters finishing together cannot both miss the last step.
        order = db.get(Order, order_id, with_for_update=True)
        if not order:
            raise NotFound("Order not found")
        if order.status != "cooking":
            raise Conflict("Start cooking this order first")
        stations = menu_repo.stations_by_item(db)
        mine = [i for i in order.items if stations.get(i.menu_item_id, "") == station]
        if not mine:
            raise Conflict("Nothing here is cooked at this counter")
        for item in mine:
            item.ready = True
        # Dishes with no counter are finished by whoever finishes last.
        if all(i.ready or not stations.get(i.menu_item_id, "") for i in order.items):
            order.status = "ready"
            note_step(db, order, "ready", staff_id)
        return order.session_id
