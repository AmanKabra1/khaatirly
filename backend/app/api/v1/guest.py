from contextlib import suppress
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Guest
from app.core.errors import Conflict
from app.integrations import hub
from app.schemas.billing import AskBill, BillOut, PayWith
from app.schemas.game import GameState, Guess, Join
from app.schemas.loyalty import Phone, Welcome
from app.schemas.menu import Menu
from app.schemas.ordering import GuestSession, JoinTable, OrderIn, OrderOut, PlacedOrder
from app.schemas.service import RequestIn, RequestOut, Wifi
from app.services import (
    billing,
    dispatch,
    game,
    loyalty,
    management,
    ordering,
    push,
    service_requests,
)

router = APIRouter()


@router.post("/guest/sessions", response_model=GuestSession)
def join(body: JoinTable):
    return ordering.join_table(body.qr_token, body.pin)


@router.get("/guest/preview/{qr_token}", response_model=Menu)
def preview(qr_token: str):
    return management.menu(ordering.menu_restaurant(qr_token))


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
    later.add_task(push.about_order, guest.restaurant_id, order.id)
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
    if body.kind == "bill":
        # So the waiter arrives knowing the amount. Nothing ordered means nothing to make.
        with suppress(Conflict):
            billing.ask(guest.restaurant_id, guest.subject)
    dispatch.run(guest.restaurant_id)
    later.add_task(hub.publish, guest.restaurant_id, "request.created", guest.subject)
    later.add_task(push.about_calls, guest.restaurant_id, guest.subject)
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


@router.get("/guest/bill", response_model=BillOut | None)
def bill(guest: Guest):
    return billing.guest_bill(guest.restaurant_id, guest.subject)


@router.post("/guest/bill", response_model=BillOut)
def ask_bill(guest: Guest, later: BackgroundTasks, body: AskBill | None = None):
    result = billing.ask(guest.restaurant_id, guest.subject, (body or AskBill()).name)
    later.add_task(hub.publish, guest.restaurant_id, "request.created", guest.subject)
    return result


@router.post("/guest/bill/pay", response_model=BillOut)
def pay_with(body: PayWith, guest: Guest, later: BackgroundTasks):
    result = billing.choose_method(guest.restaurant_id, guest.subject, body.method)
    dispatch.run(guest.restaurant_id)
    later.add_task(hub.publish, guest.restaurant_id, "request.created", guest.subject)
    later.add_task(push.about_calls, guest.restaurant_id, guest.subject)
    return result


@router.get("/guest/game", response_model=GameState)
def game_state(guest: Guest):
    return game.state(guest.restaurant_id, guest.subject)


@router.post("/guest/game/join", response_model=GameState)
def game_join(body: Join, guest: Guest):
    return game.join(guest.restaurant_id, guest.subject, body.nickname)


@router.post("/guest/game/guess", response_model=GameState)
def game_guess(body: Guess, guest: Guest):
    return game.guess(guest.restaurant_id, guest.subject, body.round_id, body.item_id)
