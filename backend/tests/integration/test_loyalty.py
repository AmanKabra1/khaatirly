from uuid import uuid4

from test_ordering_flow import _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401

PHONE = {"visitor": uuid4().hex}


def _welcome(guest):
    return client.post("/v1/guest/welcome", json=PHONE, headers=guest).json()


def _close(cafe, table):  # noqa: F811
    for order in client.get("/v1/kitchen/orders", headers=cafe["owner"]).json():
        url = f"/v1/orders/{order['id']}/status"
        for status in ("accepted", "cooking", "ready", "served"):
            client.patch(url, json={"status": status}, headers=cafe["owner"])
    closed = client.post(f"/v1/floor/tables/{table['id']}/close", headers=cafe["owner"])
    assert closed.status_code < 300


def test_second_visit_shows_last_order_and_unlocks_the_gift(cafe):  # noqa: F811
    offer = {"title": "Free kulfi", "kind": "gift", "from_visit": 2}
    gift = client.post("/v1/admin/offers", json=offer, headers=cafe["owner"]).json()
    claim = f"/v1/guest/gifts/{gift['id']}"

    table, _, guest = _seat_guest(cafe)
    first = _welcome(guest)
    assert (first["visit"], first["last_order"], first["offers"][0]["visits_left"]) == (1, [], 1)
    assert client.post(claim, json=PHONE, headers=guest).status_code == 409
    dish = _first_item(guest)
    _order(guest, dish["id"])
    _close(cafe, table)

    table, _, guest = _seat_guest(cafe)
    second = _welcome(guest)
    assert second["visit"] == 2
    assert second["last_order"] == [{"item_id": dish["id"], "name": dish["name"], "qty": 2}]
    # Not until something is ordered this time.
    assert client.post(claim, json=PHONE, headers=guest).status_code == 409
    _order(guest, dish["id"])
    assert client.post(claim, json=PHONE, headers=guest).json()["offers"][0]["gift"] == "waiting"

    due = client.get("/v1/floor/gifts", headers=cafe["owner"]).json()
    assert [(d["table"], d["title"]) for d in due] == [(table["label"], "Free kulfi")]
    client.post(f"/v1/floor/gifts/{due[0]['id']}/given", headers=cafe["owner"])
    assert _welcome(guest)["offers"][0]["gift"] == "given"

    assert client.post("/v1/guest/forget", json=PHONE, headers=guest).status_code == 204
    assert _welcome(guest)["visit"] == 1


def test_only_the_owner_sets_offers(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    body = {"title": "x"}
    assert client.post("/v1/admin/offers", json=body, headers=guest).status_code == 403
