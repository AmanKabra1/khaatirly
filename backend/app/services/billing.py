"""The bill: GST, the owner's discount, how the guest pays, and staff confirming it."""

from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.db import tenant_session
from app.core.errors import Conflict, NotFound
from app.models import Bill, DiningTable, Restaurant, ServiceRequest, TableSession
from app.repositories import billing as bill_repo
from app.repositories import loyalty as loyalty_repo
from app.repositories import ordering as order_repo
from app.repositories import service as service_repo
from app.schemas.billing import BillingSettings, BillOut, Method
from app.services.ordering import require_open_session

IST = timezone(timedelta(hours=5, minutes=30))


def financial_year(now: datetime) -> str:
    """India's year runs April to March."""
    start = now.year if now.month >= 4 else now.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def totals(subtotal: int, discount_percent: int, gst_type: str, gst_rate: int) -> dict:
    """All in paise. GST is worked out on the amount after the discount."""
    discount = (subtotal * discount_percent + 50) // 100
    taxable = subtotal - discount
    rate = gst_rate if gst_type == "regular" else 0
    gst = (taxable * rate + 50) // 100
    return {
        "subtotal_paise": subtotal,
        "discount_paise": discount,
        "discount_percent": discount_percent,
        "gst_rate": rate,
        "cgst_paise": gst // 2,
        "sgst_paise": gst - gst // 2,
        "total_paise": taxable + gst,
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


def _issue(db: Session, session_id: UUID, discount_percent: int | None) -> Bill:
    """Returns the live bill, making one if needed. A given discount replaces it."""
    restaurant_id = db.get_one(TableSession, session_id).restaurant_id
    restaurant = db.get_one(Restaurant, restaurant_id, with_for_update=True)
    current = bill_repo.live_bill(db, session_id)
    if current and (discount_percent is None or current.status == "paid"):
        if discount_percent is not None:
            raise Conflict("This bill is already paid")
        return current

    lines = [
        {"name": i.name_snapshot, "qty": i.qty, "amount_paise": i.price_snapshot * i.qty}
        for order in order_repo.orders_of_session(db, session_id)
        if order.status != "cancelled"
        for i in order.items
    ]
    if not lines:
        raise Conflict("There is nothing to bill yet")
    subtotal = sum(line["amount_paise"] for line in lines)
    if discount_percent is None:
        qualifies = subtotal >= restaurant.discount_min_paise
        discount_percent = restaurant.discount_percent if qualifies else 0
    bill_repo.void_unpaid(db, session_id)
    amounts = totals(subtotal, discount_percent, restaurant.gst_type, restaurant.gst_rate)
    now = datetime.now(IST)
    year = financial_year(now)
    bill = Bill(
        restaurant_id=restaurant_id,
        session_id=session_id,
        financial_year=year,
        number=bill_repo.next_number(db, year),
        total_paise=amounts["total_paise"],
        details={
            "restaurant_name": restaurant.name,
            "document": DOCUMENTS[restaurant.gst_type],
            "gstin": restaurant.gstin if restaurant.gst_type != "unregistered" else None,
            "lines": lines,
            **amounts,
        },
    )
    db.add(bill)
    db.flush()
    db.refresh(bill)
    return bill


def guest_bill(restaurant_id: UUID, session_id: UUID) -> BillOut | None:
    """Also works after the table closes, so the guest still sees the paid bill."""
    with tenant_session(restaurant_id) as db:
        bill = bill_repo.live_bill(db, session_id)
        return _out(db, bill) if bill else None


def ask(restaurant_id: UUID, session_id: UUID) -> BillOut:
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        return _out(db, _issue(db, session_id, None))


def choose_method(restaurant_id: UUID, session_id: UUID, method: Method) -> BillOut:
    """Records how the guest will pay and calls staff to collect or check it."""
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        bill = _issue(db, session_id, None)
        if bill.status == "paid":
            raise Conflict("This bill is already paid")
        bill.method = method
        if not any(r.kind == "bill" for r in service_repo.open_for_session(db, session_id)):
            db.add(ServiceRequest(restaurant_id=restaurant_id, session_id=session_id, kind="bill"))
        return _out(db, bill)


def make(restaurant_id: UUID, table_id: UUID, discount_percent: int) -> BillOut:
    """The owner's bill, with their own discount. It voids the unpaid one."""
    with tenant_session(restaurant_id) as db:
        sitting = order_repo.live_session_for_table(db, table_id)
        if not sitting:
            raise Conflict("Nobody is at this table")
        return _out(db, _issue(db, sitting.id, discount_percent))


def unpaid(restaurant_id: UUID) -> list[BillOut]:
    with tenant_session(restaurant_id) as db:
        return [_out(db, bill) for bill, _ in bill_repo.unpaid_with_tables(db)]


def paid(restaurant_id: UUID, bill_id: UUID, method: Method) -> UUID:
    """Staff saw the money. The sitting ends. Returns it, so its phones can be told."""
    with tenant_session(restaurant_id) as db:
        bill = db.get(Bill, bill_id, with_for_update=True)
        if not bill:
            raise NotFound("Bill not found")
        if bill.status != "unpaid":
            raise Conflict(f"This bill is already {bill.status}")
        orders = order_repo.orders_of_session(db, bill.session_id)
        if any(o.status in order_repo.ACTIVE for o in orders):
            raise Conflict("Serve or cancel this table's orders first")
        bill.status, bill.method, bill.paid_at = "paid", method, func.now()
        service_repo.finish_all(db, bill.session_id)
        loyalty_repo.drop_unclaimed(db, bill.session_id)
        db.get_one(TableSession, bill.session_id).status = "closed"
        return bill.session_id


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
        )


def save_settings(restaurant_id: UUID, data: BillingSettings) -> BillingSettings:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        for field, value in data.model_dump().items():
            setattr(row, field, value)
        row.gstin = data.gstin.strip().upper() or None
        row.upi_id = data.upi_id or None
    return settings(restaurant_id)
