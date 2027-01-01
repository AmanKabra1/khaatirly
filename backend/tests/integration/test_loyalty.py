from uuid import uuid4

from sqlalchemy import create_engine, text
from test_ordering_flow import _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401

from app.core.config import get_settings

PHONE = {"visitor": uuid4().hex}


def _welcome(guest):
    return client.post("/v1/guest/welcome", json=PHONE, headers=guest).json()


def _serve_all(cafe):  # noqa: F811
    for order in client.get("/v1/kitchen/orders", headers=cafe["owner"]).json():
        url = f"/v1/orders/{order['id']}/status"
        for status in ("accepted", "cooking", "ready", "served"):
            client.patch(url, json={"status": status}, headers=cafe["owner"])


def _close(cafe, table):  # noqa: F811
    _serve_all(cafe)
    closed = client.post(f"/v1/floor/tables/{table['id']}/close", headers=cafe["owner"])
    assert closed.status_code < 300


def _pay(cafe, guest):  # noqa: F811
    _serve_all(cafe)
    bill = client.post("/v1/guest/bill", headers=guest).json()
    url = f"/v1/floor/bills/{bill['id']}/paid"
    assert client.post(url, json={"method": "cash"}, headers=cafe["owner"]).status_code == 204


def _yesterday(cafe, days=1):  # noqa: F811
    """Moves every paid bill back, as if those visits were on an earlier day."""
    with create_engine(get_settings().migration_database_url).begin() as db:
        db.execute(
            text(
                "UPDATE bill SET paid_at = paid_at - make_interval(days => :d) "
                "WHERE restaurant_id = :r"
            ),
            {"d": days, "r": cafe["id"]},
        )


def _gift(cafe, **extra):  # noqa: F811
    offer = {"title": "Free kulfi", "kind": "gift", "from_visit": 2, **extra}
    gift = client.post("/v1/admin/offers", json=offer, headers=cafe["owner"]).json()
    return f"/v1/guest/gifts/{gift['id']}"


def test_a_paid_visit_on_another_day_unlocks_the_gift(cafe):  # noqa: F811
    claim = _gift(cafe)
    _, _, guest = _seat_guest(cafe)
    first = _welcome(guest)
    assert (first["visit"], first["last_order"], first["offers"][0]["visits_left"]) == (1, [], 1)
    assert client.post(claim, json=PHONE, headers=guest).status_code == 409
    dish = _first_item(guest)
    _order(guest, dish["id"], visitor=PHONE["visitor"])
    _pay(cafe, guest)

    # The same day again is still the first visit.
    table, _, guest = _seat_guest(cafe)
    assert _welcome(guest)["visit"] == 1
    _close(cafe, table)
    _yesterday(cafe)

    table, _, guest = _seat_guest(cafe)
    second = _welcome(guest)
    assert second["visit"] == 2
    assert second["last_order"] == [{"item_id": dish["id"], "name": dish["name"], "qty": 2}]
    assert second["offers"][0]["blocked"] == "order_first"
    assert client.post(claim, json=PHONE, headers=guest).status_code == 409
    _order(guest, dish["id"], visitor=PHONE["visitor"])
    assert client.post(claim, json=PHONE, headers=guest).json()["offers"][0]["gift"] == "waiting"

    due = client.get("/v1/floor/gifts", headers=cafe["owner"]).json()
    assert [(d["table"], d["title"]) for d in due] == [(table["label"], "Free kulfi")]
    client.post(f"/v1/floor/gifts/{due[0]['id']}/given", headers=cafe["owner"])
    assert _welcome(guest)["offers"][0]["gift"] == "given"

    assert client.post("/v1/guest/forget", json=PHONE, headers=guest).status_code == 204
    assert _welcome(guest)["visit"] == 1


def test_an_unpaid_visit_does_not_count(cafe):  # noqa: F811
    table, _, guest = _seat_guest(cafe)
    _order(guest, _first_item(guest)["id"], visitor=PHONE["visitor"])
    _close(cafe, table)
    _, _, guest = _seat_guest(cafe)
    assert _welcome(guest)["visit"] == 1


def test_one_gift_for_a_table_and_only_for_phones_that_ordered(cafe):  # noqa: F811
    asha, neel, riya = ({"visitor": uuid4().hex} for _ in range(3))
    _, _, guest = _seat_guest(cafe)
    dish = _first_item(guest)
    # One dish is not enough for the gift; the table's four together are.
    claim = _gift(cafe, from_visit=1, min_order_paise=dish["price_paise"] * 3)

    def state(phone):
        reply = client.post("/v1/guest/welcome", json=phone, headers=guest).json()
        return reply["offers"][0]["blocked"]

    _order(guest, dish["id"], qty=1, visitor=asha["visitor"])
    assert state(asha) == "min_order"
    assert state(riya) == "order_first"
    _order(guest, dish["id"], qty=3, visitor=neel["visitor"])
    assert client.post(claim, json=riya, headers=guest).status_code == 409
    assert client.post(claim, json=asha, headers=guest).status_code == 200
    assert state(neel) == "table_taken"
    assert client.post(claim, json=neel, headers=guest).status_code == 409


def test_only_the_owner_sets_offers(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    body = {"title": "x"}
    assert client.post("/v1/admin/offers", json=body, headers=guest).status_code == 403


def test_only_looking_at_the_menu_saves_nothing(cafe):  # noqa: F811
    table, _, guest = _seat_guest(cafe)
    assert _welcome(guest)["visit"] == 1
    _close(cafe, table)
    _, _, guest = _seat_guest(cafe)
    assert _welcome(guest)["visit"] == 1

    preview = client.get(f"/v1/guest/preview/{table['qr_token']}")
    assert preview.status_code == 200 and "items" in preview.json()
    assert client.get("/v1/guest/preview/nonsense").status_code == 404
