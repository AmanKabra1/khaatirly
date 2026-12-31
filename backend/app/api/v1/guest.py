from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Guest
from app.integrations import hub
from app.schemas.loyalty import Phone, Welcome
from app.schemas.menu import Menu
from app.schemas.ordering import GuestSession, JoinTable, OrderIn, OrderOut, PlacedOrder
from app.schemas.service import RequestIn, RequestOut, Wifi
from app.services import dispatch, loyalty, management, ordering, service_requests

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
    dispatch.run(guest.restaurant_id)
    later.add_task(hub.publish, guest.restaurant_id, "order.created", guest.subject)
    return order


@router.get("/guest/wifi", response_model=Wifi)
def wifi(guest: Guest):
    return service_requests.guest_wifi(guest.restaurant_id, guest.subject)


@router.get("/guest/requests", response_model=list[RequestOut])
def my_requests(guest: Guest):
    return service_requests.mine(guest.restaurant_id, guest.subject)


@router.post("/requests", response_model=RequestOut, status_code=201)
def ring(body: RequestIn, guest: Guest, later: BackgroundTasks):
    request = service_requests.ring(guest.restaurant_id, guest.subject, body.kind)
    dispatch.run(guest.restaurant_id)
    later.add_task(hub.publish, guest.restaurant_id, "request.created", guest.subject)
    return request


@router.post("/guest/welcome", response_model=Welcome)
def welcome(body: Phone, guest: Guest):
    return loyalty.welcome(guest.restaurant_id, guest.subject, body.visitor)


@router.post("/guest/gifts/{offer_id}", response_model=Welcome)
def claim_gift(offer_id: UUID, body: Phone, guest: Guest, later: BackgroundTasks):
    result = loyalty.claim_gift(guest.restaurant_id, guest.subject, body.visitor, offer_id)
    later.add_task(hub.publish, guest.restaurant_id, "request.created", guest.subject)
    return result


@router.post("/guest/forget", status_code=204)
def forget(body: Phone, guest: Guest):
    loyalty.forget(guest.restaurant_id, guest.subject, body.visitor)
