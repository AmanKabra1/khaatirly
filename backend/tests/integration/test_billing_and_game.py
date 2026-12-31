from uuid import uuid4

from app.services import game
from app.services.billing import totals
from tests.integration.test_ordering_flow import (  # noqa: F401
    _first_item,
    _order,
    _seat_guest,
    cafe,
    client,
)
from tests.integration.test_waiters import _waiter, _work


def _serve(cafe, order_id):  # noqa: F811
    for status in ("accepted", "cooking", "ready", "served"):
        url = f"/v1/orders/{order_id}/status"
        client.patch(url, json={"status": status}, headers=cafe["owner"])


def test_gst_is_charged_on_the_amount_after_discount():
    amounts = totals(100_000, 10, "regular", 5)
    assert amounts["discount_paise"] == 10_000
    assert (amounts["cgst_paise"], amounts["sgst_paise"]) == (2_250, 2_250)
    assert amounts["total_paise"] == 94_500
    assert totals(100_000, 0, "composition", 5)["total_paise"] == 100_000


def test_a_table_keeps_its_waiter_until_it_pays(cafe):  # noqa: F811
    client.put(
        "/v1/admin/service",
        json={"self_start": True, "orders_per_waiter": 1},
        headers=cafe["owner"],
    )
    ravi = _waiter(cafe, "ravi")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=ravi)
    _, _, guest = _seat_guest(cafe)
    dish = _first_item(guest)["id"]
    first = _order(guest, dish, uuid4().hex).json()
    meena = _waiter(cafe, "meena")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=meena)
    _serve(cafe, first["id"])

    second = _order(guest, dish, uuid4().hex).json()
    assert [t["id"] for t in _work(ravi)] == [second["id"]]
    assert _work(meena) == []


def test_bill_is_made_again_after_more_food_and_paying_ends_the_sitting(cafe):  # noqa: F811
    settings = {
        "gst_type": "regular",
        "gst_rate": 5,
        "gstin": "",
        "upi_id": "cafe@upi",
        "discount_percent": 10,
        "discount_min_paise": 0,
        "games_on": True,
    }
    client.put("/v1/admin/billing", json=settings, headers=cafe["owner"])
    ravi = _waiter(cafe, "ravi")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=ravi)
    _, _, guest = _seat_guest(cafe)
    assert client.post("/v1/guest/bill", headers=guest).status_code == 409

    dish = _first_item(guest)
    first = _order(guest, dish["id"], uuid4().hex).json()
    bill = client.post("/v1/guest/bill", headers=guest).json()
    assert bill["subtotal_paise"] == first["total_paise"]
    assert bill["upi_link"].startswith("upi://pay?pa=cafe@upi")
    assert client.post("/v1/guest/bill", headers=guest).json()["id"] == bill["id"]

    second = _order(guest, dish["id"], uuid4().hex).json()
    assert client.get("/v1/guest/bill", headers=guest).json() is None
    chosen = client.post("/v1/guest/bill/pay", json={"method": "cash"}, headers=guest).json()
    assert chosen["number"] != bill["number"]

    task = next(t for t in _work(ravi) if t["kind"] == "request")
    assert task["bill_id"] == chosen["id"] and task["title"].startswith("Collect")
    paid = f"/v1/waiter/bills/{chosen['id']}/paid"
    assert client.post(paid, json={"method": "cash"}, headers=ravi).status_code == 409
    _serve(cafe, first["id"])
    _serve(cafe, second["id"])
    assert client.post(paid, json={"method": "cash"}, headers=ravi).status_code == 204
    assert client.get("/v1/guest/orders", headers=guest).status_code == 401
    assert client.get("/v1/guest/bill", headers=guest).json()["status"] == "paid"
    assert _work(ravi) == []


def test_guess_the_dish_needs_an_order_and_scores_a_right_answer(cafe, monkeypatch):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    join = {"nickname": "Spice"}
    assert client.post("/v1/guest/game/join", json=join, headers=guest).status_code == 409

    category = client.get("/v1/admin/menu", headers=cafe["owner"]).json()["categories"][0]["id"]
    for name in ("Dal", "Roti", "Kheer"):
        item = {"category_id": category, "name": name, "price_paise": 5000, "diet": "veg"}
        client.post("/v1/admin/items", json=item, headers=cafe["owner"])
    _order(guest, _first_item(guest)["id"], uuid4().hex)
    state = client.post("/v1/guest/game/join", json=join, headers=guest).json()
    assert state["answer"] is None and len(state["clues"]) == 1

    monkeypatch.setattr(game.secrets, "choice", lambda dishes: dishes[0])
    right = None
    for choice in state["choices"]:
        body = {"round_id": state["round_id"], "item_id": choice["id"]}
        reply = client.post("/v1/guest/game/guess", json=body, headers=guest)
        if reply.status_code == 200:
            right = reply.json()
    assert right["guessed"] is True
    again = client.post("/v1/guest/game/guess", json=body, headers=guest)
    assert again.status_code == 409
