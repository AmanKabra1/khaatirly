from uuid import uuid4

from test_ordering_flow import _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401


def _waiter(cafe, login):  # noqa: F811
    body = {"name": login.title(), "login": login, "pin": "123456", "role": "waiter"}
    client.post("/v1/admin/staff", json=body, headers=cafe["owner"])
    signed = client.post(
        "/v1/auth/staff",
        json={"restaurant_code": cafe["code"], "login": login, "pin": "123456"},
    )
    return {"Authorization": f"Bearer {signed.json()['access_token']}"}


def _board(cafe):  # noqa: F811
    return client.get("/v1/floor/board", headers=cafe["owner"]).json()


def _work(waiter):
    return client.get("/v1/waiter/work", headers=waiter).json()["tasks"]


def test_guest_starts_with_the_printed_pin_unless_the_owner_turns_it_off(cafe):  # noqa: F811
    table = client.get("/v1/floor/tables", headers=cafe["owner"]).json()[0]
    body = {"qr_token": table["qr_token"], "pin": table["card_pin"]}
    wrong = {**body, "pin": f"{(int(body['pin']) + 1) % 10_000:04d}"}
    assert client.post("/v1/guest/sessions", json=wrong).status_code == 401
    assert client.post("/v1/guest/sessions", json=body).status_code == 200
    assert client.post("/v1/guest/sessions", json=body).status_code == 200

    client.post(f"/v1/floor/tables/{table['id']}/close", headers=cafe["owner"])
    settings = {"self_start": False, "orders_per_waiter": 3}
    client.put("/v1/admin/service", json=settings, headers=cafe["owner"])
    assert client.post("/v1/guest/sessions", json=body).status_code == 409
    assert client.get("/v1/floor/tables", headers=cafe["owner"]).json()[0]["card_pin"] is None


def test_work_goes_to_waiters_within_the_limit_and_owner_can_add_more(cafe):  # noqa: F811
    client.put(
        "/v1/admin/service",
        json={"self_start": True, "orders_per_waiter": 1},
        headers=cafe["owner"],
    )
    waiter = _waiter(cafe, "ravi")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=waiter)
    _, _, guest = _seat_guest(cafe)
    dish = _first_item(guest)["id"]
    first = _order(guest, dish, uuid4().hex).json()
    # A second table. The first table's own orders would stay with its waiter.
    _, _, other = _seat_guest(cafe, 1)
    second = _order(other, dish, uuid4().hex).json()

    assert [t["id"] for t in _work(waiter)] == [first["id"]]
    assert client.get("/v1/guest/orders", headers=guest).json()[0]["waiter"] == "Ravi"
    waiting = [t for t in _board(cafe)["tasks"] if not t["waiter_id"]]
    assert [t["id"] for t in waiting] == [second["id"]]

    body = {"kind": "order", "id": second["id"], "waiter_id": _board(cafe)["waiters"][0]["id"]}
    assert client.post("/v1/floor/assign", json=body, headers=waiter).status_code == 403
    assert client.post("/v1/floor/assign", json=body, headers=cafe["owner"]).status_code == 204
    assert len(_work(waiter)) == 2

    done = f"/v1/waiter/tasks/order/{first['id']}/done"
    assert client.post(done, headers=waiter).status_code == 409
    for status in ("accepted", "cooking", "ready"):
        url = f"/v1/orders/{first['id']}/status"
        client.patch(url, json={"status": status}, headers=cafe["owner"])
    assert client.post(done, headers=waiter).status_code == 204
    assert [t["id"] for t in _work(waiter)] == [second["id"]]

    # Going off duty hands the work back.
    client.put("/v1/waiter/duty", json={"on_duty": False}, headers=waiter)
    assert _work(waiter) == []
    assert all(t["waiter_id"] is None for t in _board(cafe)["tasks"])
