"""The Phase 1 path through the real API and database."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.cli import add_sample_menu, create_restaurant
from app.core.config import get_settings
from app.integrations import hub
from app.main import app
from app.services import auth, ordering

client = TestClient(app)
PASSWORD = "test-password-123"
TABLES = (
    "push_subscription",
    "game_guess",
    "game_round",
    "game_player",
    "expense",
    "diary_event",
    "order_item",
    "customer_order",
    "bill",
    "gift_claim",
    "visitor",
    "offer",
    "service_request",
    "table_session",
    "refresh_token",
    "menu_item",
    "category",
    "dining_table",
    "staff",
)


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    events = []
    monkeypatch.setattr(hub, "publish", lambda *args: events.append(args[1]))
    for limit in (auth.attempts, ordering.joins, ordering.orders_per_table):
        limit._hits.clear()
    return events


def _remove(restaurant_id):
    engine = create_engine(get_settings().migration_database_url)
    with engine.begin() as db:
        for table in TABLES:
            db.execute(text(f"DELETE FROM {table} WHERE restaurant_id = :r"), {"r": restaurant_id})
        db.execute(text("DELETE FROM restaurant WHERE id = :r"), {"r": restaurant_id})


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _make_restaurant():
    code = f"t-{uuid4().hex[:10]}"
    email = f"{code}@example.test"
    restaurant = create_restaurant("Test Cafe", code, email, PASSWORD)
    add_sample_menu(restaurant)
    signed_in = client.post("/v1/auth/owner", json={"email": email, "password": PASSWORD})
    # Most tests are about the kitchen onwards. Approval has its own test.
    owner = _bearer(signed_in.json()["access_token"])
    service = client.get("/v1/admin/service", headers=owner).json()
    client.put("/v1/admin/service", json={**service, "approve_orders": False}, headers=owner)
    return restaurant.id, code, signed_in.json()


@pytest.fixture
def cafe():
    restaurant_id, code, tokens = _make_restaurant()
    yield {
        "id": restaurant_id,
        "code": code,
        "tokens": tokens,
        "owner": _bearer(tokens["access_token"]),
    }
    _remove(restaurant_id)


def _seat_guest(cafe, index=0):
    table = client.get("/v1/floor/tables", headers=cafe["owner"]).json()[index]
    pin = client.post(f"/v1/floor/tables/{table['id']}/open", headers=cafe["owner"]).json()["pin"]
    joined = client.post("/v1/guest/sessions", json={"qr_token": table["qr_token"], "pin": pin})
    return table, pin, _bearer(joined.json()["token"])


def _order(guest, item, key=None, qty=2, visitor=None):
    body = {"idempotency_key": key or uuid4().hex, "lines": [{"item_id": item, "qty": qty}]}
    if visitor:
        body["visitor"] = visitor
    return client.post("/v1/orders", json=body, headers=guest)


def _first_item(guest):
    return client.get("/v1/guest/menu", headers=guest).json()["items"][0]


def test_order_reaches_the_kitchen_and_moves_to_served(cafe, quiet):
    table, _, guest = _seat_guest(cafe)
    item = _first_item(guest)

    placed = _order(guest, item["id"])
    assert placed.status_code == 201
    assert placed.json()["total_paise"] == item["price_paise"] * 2

    tickets = client.get("/v1/kitchen/orders", headers=cafe["owner"]).json()
    assert [(t["id"], t["table"]) for t in tickets] == [(placed.json()["id"], table["label"])]

    url = f"/v1/orders/{placed.json()['id']}/status"
    assert client.patch(url, json={"status": "served"}, headers=cafe["owner"]).status_code == 409
    for status in ("accepted", "cooking", "ready", "served"):
        response = client.patch(url, json={"status": status}, headers=cafe["owner"])
        assert response.status_code == 204
    assert client.get("/v1/guest/orders", headers=guest).json()[0]["status"] == "served"
    assert "order.created" in quiet


def test_double_tap_makes_one_order(cafe):
    _, _, guest = _seat_guest(cafe)
    item = _first_item(guest)["id"]
    key = uuid4().hex

    with ThreadPoolExecutor(4) as pool:
        replies = list(pool.map(lambda _: _order(guest, item, key), range(4)))

    assert {r.status_code for r in replies} == {201}
    assert len({r.json()["id"] for r in replies}) == 1
    assert len(client.get("/v1/guest/orders", headers=guest).json()) == 1


def test_sold_out_item_and_closed_table_are_refused(cafe):
    table, _, guest = _seat_guest(cafe)
    item = _first_item(guest)
    client.put(
        f"/v1/admin/items/{item['id']}", json={**item, "sold_out": True}, headers=cafe["owner"]
    )
    assert _order(guest, item["id"]).status_code == 409

    client.post(f"/v1/floor/tables/{table['id']}/close", headers=cafe["owner"])
    assert client.get("/v1/guest/orders", headers=guest).status_code == 401


def test_wrong_pins_lock_the_table(cafe):
    table, pin, _ = _seat_guest(cafe)
    wrong = "0000" if pin != "0000" else "1111"
    join = {"qr_token": table["qr_token"], "pin": wrong}
    for _ in range(ordering.MAX_PIN_FAILURES):
        assert client.post("/v1/guest/sessions", json=join).status_code == 401
        ordering.joins._hits.clear()

    assert client.post("/v1/guest/sessions", json={**join, "pin": pin}).status_code == 429


def test_one_restaurant_cannot_use_anothers_menu(cafe):
    other_id, _, other = _make_restaurant()
    try:
        theirs = client.get("/v1/admin/menu", headers=_bearer(other["access_token"])).json()
        _, _, guest = _seat_guest(cafe)

        assert _order(guest, theirs["items"][0]["id"]).status_code == 409
        stolen = {**theirs["items"][0], "category_id": theirs["categories"][0]["id"]}
        reply = client.post("/v1/admin/items", json=stolen, headers=cafe["owner"])
        assert reply.status_code == 404
    finally:
        _remove(other_id)


def test_roles_and_refresh_tokens(cafe):
    _, _, guest = _seat_guest(cafe)
    assert client.get("/v1/admin/menu", headers=guest).status_code == 403
    client.post(
        "/v1/admin/staff",
        headers=cafe["owner"],
        json={"name": "Ravi", "login": "ravi", "pin": "482913"},
    )
    kitchen = client.post(
        "/v1/auth/staff",
        json={"restaurant_code": cafe["code"], "login": "ravi", "pin": "482913"},
    ).json()
    headers = _bearer(kitchen["access_token"])
    assert client.get("/v1/kitchen/orders", headers=headers).status_code == 200
    assert client.get("/v1/admin/menu", headers=headers).status_code == 403

    old = {"refresh_token": cafe["tokens"]["refresh_token"]}
    assert client.post("/v1/auth/refresh", json=old).status_code == 200
    assert client.post("/v1/auth/refresh", json=old).status_code == 401
