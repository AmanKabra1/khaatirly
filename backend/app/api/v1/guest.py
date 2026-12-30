from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Guest
from app.integrations import hub
from app.schemas.menu import Menu
from app.schemas.ordering import GuestSession, JoinTable, OrderIn, OrderOut, PlacedOrder
from app.services import management, ordering

router = APIRouter()


@router.post("/guest/sessions", response_model=GuestSession)
def join(body: JoinTable):
    return ordering.join_table(body.qr_token, body.pin)


@router.get("/guest/menu", response_model=Menu)
def menu(guest: Guest):
    return management.menu(guest.restaurant_id)


@router.get("/guest/orders", response_model=list[OrderOut])
def my_orders(guest: Guest):
    return ordering.session_orders(guest.restaurant_id, guest.subject)


@router.post("/orders", response_model=PlacedOrder, status_code=201)
def place(body: OrderIn, guest: Guest, later: BackgroundTasks):
    order = ordering.place_order(guest.restaurant_id, guest.subject, body)
    later.add_task(hub.publish, guest.restaurant_id, "order.created", guest.subject)
    return order
