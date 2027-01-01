from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Kitchen, Owner
from app.integrations import hub
from app.schemas.billing import BillOut, PayWith
from app.schemas.loyalty import GiftDue
from app.schemas.money import EventOut
from app.schemas.ordering import OrderOut, StatusChange, TableOut
from app.schemas.service import RequestOut
from app.services import billing, dispatch, loyalty, management, money, ordering, service_requests

router = APIRouter()


@router.get("/kitchen/orders", response_model=list[OrderOut])
def orders(staff: Kitchen):
    return ordering.kitchen_orders(staff.restaurant_id)


@router.patch("/orders/{order_id}/status", status_code=204)
def change(order_id: UUID, body: StatusChange, staff: Kitchen, later: BackgroundTasks):
    session_id = ordering.change_status(staff.restaurant_id, order_id, body.status, body.reason)
    dispatch.run(staff.restaurant_id)
    later.add_task(hub.publish, staff.restaurant_id, "order.status", session_id)


@router.get("/floor/tables", response_model=list[TableOut])
def tables(staff: Kitchen):
    return management.tables(staff.restaurant_id)


@router.post("/floor/tables/{table_id}/open")
def open_table(table_id: UUID, staff: Kitchen) -> dict[str, str]:
    return {"pin": management.open_table(staff.restaurant_id, table_id)}


@router.post("/floor/tables/{table_id}/close", status_code=204)
def close_table(table_id: UUID, staff: Kitchen, later: BackgroundTasks):
    session_id = management.close_table(staff.restaurant_id, table_id)
    if session_id:
        later.add_task(hub.publish, staff.restaurant_id, "table.closed", session_id)


@router.get("/floor/requests", response_model=list[RequestOut])
def requests(staff: Kitchen):
    return service_requests.waiting(staff.restaurant_id)


@router.post("/floor/requests/{request_id}/done", status_code=204)
def finish_request(request_id: UUID, staff: Kitchen, later: BackgroundTasks):
    session_id = service_requests.done(staff.restaurant_id, request_id)
    dispatch.run(staff.restaurant_id)
    later.add_task(hub.publish, staff.restaurant_id, "request.done", session_id)


@router.get("/floor/gifts", response_model=list[GiftDue])
def gifts(staff: Kitchen):
    return loyalty.gifts_due(staff.restaurant_id)


@router.post("/floor/gifts/{claim_id}/given", status_code=204)
def gift_given(claim_id: UUID, staff: Kitchen, later: BackgroundTasks):
    session_id = loyalty.gift_given(staff.restaurant_id, claim_id)
    later.add_task(hub.publish, staff.restaurant_id, "request.done", session_id)


@router.get("/floor/bills", response_model=list[BillOut])
def bills(staff: Owner):
    return billing.unpaid(staff.restaurant_id)


@router.post("/floor/bills/{bill_id}/paid", status_code=204)
def bill_paid(bill_id: UUID, body: PayWith, staff: Owner, later: BackgroundTasks):
    session_id = billing.paid(staff.restaurant_id, bill_id, body.method, staff.subject)
    dispatch.run(staff.restaurant_id)
    later.add_task(hub.publish, staff.restaurant_id, "table.closed", session_id)


@router.get("/floor/events", response_model=list[EventOut])
def events(staff: Kitchen):
    return money.coming_up(staff.restaurant_id)
