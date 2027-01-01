"""The bill: GST, the owner's discount, how the guest pays, and staff confirming it."""

from datetime import UTC, datetime, timedelta, timezone
from urllib.parse import quote, urlencode
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.models import (
    Bill,
    DiningTable,
    Order,
    Restaurant,
    ServiceRequest,
    Staff,
    TableSession,
)
from app.repositories import billing as bill_repo
from app.repositories import loyalty as loyalty_repo
from app.repositories import ordering as order_repo
from app.repositories import service as service_repo
from app.schemas.billing import BillingSettings, BillOut, Method
from app.services.ordering import require_open_session

IST = timezone(timedelta(hours=5, minutes=30))
# How long a phone is still shown a paid bill. After that, scanning starts fresh.
RECEIPT_KEPT = timedelta(hours=1)


def financial_year(now: datetime) -> str:
    """India's year runs April to March."""
    start = now.year if now.month >= 4 else now.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def totals(
    subtotal: int,
    discount_percent: int,
    gst_type: str,
    gst_rate: int,
    extra_taxes: list[dict] | tuple = (),
) -> dict:
    """All in paise. GST is worked out on the amount after the discount."""
    discount = (subtotal * discount_percent + 50) // 100
    taxable = subtotal - discount
    rate = gst_rate if gst_type == "regular" else 0
    gst = (taxable * rate + 50) // 100
    # The owner's own taxes are on the same amount as GST, and GST is not added on them.
    extras = [
        {**tax, "amount_paise": (taxable * round(tax["percent"] * 100) + 5_000) // 10_000}
        for tax in extra_taxes
    ]
    return {
        "subtotal_paise": subtotal,
        "discount_paise": discount,
        "discount_percent": discount_percent,
        "gst_rate": rate,
        "cgst_paise": gst // 2,
        "sgst_paise": gst - gst // 2,
        "extra_taxes": extras,
        "total_paise": taxable + gst + sum(tax["amount_paise"] for tax in extras),
    }


DOCUMENTS = {"regular": "Tax invoice", "composition": "Bill of supply", "unregistered": "Bill"}


def _upi_link(upi_id: str, name: str, total: int, number: str) -> str:
    query = {
        "pa": upi_id,
        "pn": name,
        "am": f"{total / 100:.2f}",
        "cu": "INR",
        "tn": f"Bill {number}",
    }
    return "upi://pay?" + urlencode(query, quote_via=quote, safe="@")


def _out(db: Session, bill: Bill) -> BillOut:
    sitting = db.get_one(TableSession, bill.session_id)
    restaurant = db.get_one(Restaurant, bill.restaurant_id)
    number = f"{bill.financial_year}/{bill.number:04d}"
    link = None
    if restaurant.upi_id and bill.status == "unpaid":
        link = _upi_link(restaurant.upi_id, restaurant.name, bill.total_paise, number)
    return BillOut(
        id=bill.id,
        number=number,
        created_at=bill.created_at,
        status=bill.status,
        method=bill.method,
        table=db.get_one(DiningTable, sitting.table_id).label,
        upi_link=link,
        **bill.details,
    )


def _paid_ids(db: Session, session_id: UUID) -> set[UUID]:
    return {bill.id for bill in bill_repo.paid_of_session(db, session_id)}


def _unbilled(db: Session, session_id: UUID) -> list[Order]:
    """Orders that still have to be paid for."""
    paid_ids = _paid_ids(db, session_id)
    return [
        order
        for order in order_repo.orders_of_session(db, session_id)
        if order.status != "cancelled" and order.bill_id not in paid_ids
    ]


def _merged_lines(orders: list[Order]) -> list[dict]:
    """The same dish ordered twice, by one phone or several, is one line."""
    lines: dict[tuple[str, int], dict] = {}
    for order in orders:
        for item in order.items:
            key = (item.name_snapshot, item.price_snapshot)
            line = lines.setdefault(key, {"name": key[0], "qty": 0, "amount_paise": 0})
            line["qty"] += item.qty
            line["amount_paise"] += item.price_snapshot * item.qty
    return list(lines.values())


def _create(
    db: Session,
    restaurant: Restaurant,
    session_id: UUID,
    orders: list[Order],
    *,
    discount_percent: int | None,
    payer: str | None,
    started_by: str,
    method: str | None = None,
) -> Bill:
    lines = _merged_lines(orders)
    subtotal = sum(line["amount_paise"] for line in lines)
    manual = discount_percent is not None
    if discount_percent is None:
        qualifies = subtotal >= restaurant.discount_min_paise
        discount_percent = restaurant.discount_percent if qualifies else 0
    amounts = totals(
        subtotal,
        discount_percent,
        restaurant.gst_type,
        restaurant.gst_rate,
        restaurant.extra_taxes,
    )
    year = financial_year(datetime.now(IST))
    bill = Bill(
        restaurant_id=restaurant.id,
        session_id=session_id,
        started_by=started_by,
        method=method,
        financial_year=year,
        number=bill_repo.next_number(db, year),
        total_paise=amounts["total_paise"],
        details={
            "restaurant_name": restaurant.name,
            "document": DOCUMENTS[restaurant.gst_type],
            "gstin": restaurant.gstin if restaurant.gst_type != "unregistered" else None,
            "lines": lines,
            "payer": payer,
            "manual_discount": manual,
            **amounts,
        },
    )
    db.add(bill)
    db.flush()
    for order in orders:
        order.bill_id = bill.id
    db.refresh(bill)
    return bill


def _issue(
    db: Session,
    session_id: UUID,
    *,
    discount_percent: int | None = None,
    payer: str | None = None,
    started_by: str = "Guest",
) -> Bill:
    """The table's unpaid bill, made now if there is none."""
    restaurant_id = db.get_one(TableSession, session_id).restaurant_id
    restaurant = db.get_one(Restaurant, restaurant_id, with_for_update=True)
    unpaid_bills = bill_repo.unpaid_of_session(db, session_id)
    if unpaid_bills and discount_percent is None:
        return unpaid_bills[0]
    orders = _unbilled(db, session_id)
    if not orders:
        raise Conflict("There is nothing to bill yet")
    # Food ordered after the owner's bill keeps the owner's discount.
    if discount_percent is None:
        discount_percent = bill_repo.owner_discount(db, session_id)
    bill_repo.void_unpaid(db, session_id)
    return _create(
        db,
        restaurant,
        session_id,
        orders,
        discount_percent=discount_percent,
        payer=payer,
        started_by=started_by,
    )


def _current(db: Session, session_id: UUID) -> Bill | None:
    """The bill waiting for money, or the receipt once all is paid."""
    unpaid_bills = bill_repo.unpaid_of_session(db, session_id)
    if unpaid_bills:
        return unpaid_bills[0]
    if _unbilled(db, session_id) and db.get_one(TableSession, session_id).status == "open":
        return None
    receipts = bill_repo.paid_of_session(db, session_id)
    return receipts[0] if receipts else None


def guest_bill(restaurant_id: UUID, session_id: UUID) -> BillOut | None:
    """Also works after the table closes, so the guest still sees the paid bill."""
    with tenant_session(restaurant_id) as db:
        bill = _current(db, session_id)
        if bill is None or (bill.paid_at and datetime.now(UTC) - bill.paid_at > RECEIPT_KEPT):
            return None
        return _out(db, bill)


def ask(restaurant_id: UUID, session_id: UUID, name: str = "") -> BillOut:
    """One bill for the whole table. The first person to ask is recorded on it."""
    who = name.strip()
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        bill = _issue(db, session_id, payer=who or None, started_by=who or "Guest")
        return _out(db, bill)


def choose_method(restaurant_id: UUID, session_id: UUID, method: Method) -> BillOut:
    """Records how the guest will pay and calls staff to collect or check it."""
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        bill = _current(db, session_id)
        if bill and bill.status == "paid":
            raise Conflict("This bill is already paid")
        bill = bill or _issue(db, session_id)
        bill.method = method
        if not any(r.kind == "bill" for r in service_repo.open_for_session(db, session_id)):
            db.add(ServiceRequest(restaurant_id=restaurant_id, session_id=session_id, kind="bill"))
        return _out(db, bill)


def make(restaurant_id: UUID, table_id: UUID, discount_percent: int) -> BillOut:
    """The owner's bill for the whole table, with their own discount."""
    with tenant_session(restaurant_id) as db:
        sitting = order_repo.live_session_for_table(db, table_id)
        if not sitting:
            raise Conflict("Nobody is at this table")
        bill = _issue(db, sitting.id, discount_percent=discount_percent, started_by="Owner")
        return _out(db, bill)


def unpaid(restaurant_id: UUID) -> list[BillOut]:
    with tenant_session(restaurant_id) as db:
        return [_out(db, bill) for bill, _ in bill_repo.unpaid_with_tables(db)]


def recent(restaurant_id: UUID) -> list[BillOut]:
    """The last bills, so the owner can see who got which discount."""
    with tenant_session(restaurant_id) as db:
        return [_out(db, bill) for bill in bill_repo.latest(db, 10)]


def paid(restaurant_id: UUID, bill_id: UUID, method: Method, staff_id: UUID) -> UUID:
    """Staff saw the money. Once everything is paid the sitting ends.

    Returns the sitting, so its phones can be told."""
    with tenant_session(restaurant_id) as db:
        bill = db.get(Bill, bill_id, with_for_update=True)
        if not bill:
            raise NotFound("Bill not found")
        if bill.status != "unpaid":
            raise Conflict(f"This bill is already {bill.status}")
        orders = order_repo.orders_of_session(db, bill.session_id)
        if any(o.bill_id == bill.id and o.status in order_repo.ACTIVE for o in orders):
            raise Conflict("Serve or cancel these orders first")
        bill.status, bill.method, bill.paid_at = "paid", method, func.now()
        receiver = db.get(Staff, staff_id)
        bill.received_by = receiver.name if receiver else None
        db.flush()
        if not _unbilled(db, bill.session_id):
            service_repo.finish_all(db, bill.session_id)
            loyalty_repo.drop_unclaimed(db, bill.session_id)
            db.get_one(TableSession, bill.session_id).status = "closed"
        elif not bill_repo.unpaid_of_session(db, bill.session_id):
            for request in service_repo.open_for_session(db, bill.session_id):
                if request.kind == "bill":
                    request.status = "done"
        return bill.session_id


def _reissue_unpaid(db: Session, restaurant: Restaurant) -> None:
    """New tax or discount settings apply to bills that nobody has paid yet."""
    for old, _ in bill_repo.unpaid_with_tables(db):
        orders = [
            o for o in order_repo.orders_of_session(db, old.session_id) if o.bill_id == old.id
        ]
        old.status = "void"
        db.flush()
        if not orders:
            continue
        manual = old.details.get("manual_discount")
        _create(
            db,
            restaurant,
            old.session_id,
            orders,
            discount_percent=old.details["discount_percent"] if manual else None,
            payer=old.details.get("payer"),
            started_by=old.started_by,
            method=old.method,
        )


def settings(restaurant_id: UUID) -> BillingSettings:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        return BillingSettings(
            gst_type=row.gst_type,
            gst_rate=row.gst_rate,
            gstin=row.gstin or "",
            upi_id=row.upi_id or "",
            discount_percent=row.discount_percent,
            discount_min_paise=row.discount_min_paise,
            games_on=row.games_on,
            extra_taxes=row.extra_taxes,
        )


def save_settings(restaurant_id: UUID, data: BillingSettings) -> BillingSettings:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        for field, value in data.model_dump().items():
            setattr(row, field, value)
        row.gstin = data.gstin.strip().upper() or None
        row.upi_id = data.upi_id or None
        db.flush()
        _reissue_unpaid(db, db.get_one(Restaurant, restaurant_id, with_for_update=True))
    return settings(restaurant_id)
