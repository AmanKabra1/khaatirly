from uuid import uuid4

from test_ordering_flow import _seat_guest, cafe, client, quiet  # noqa: F401
from test_waiters import _waiter


def test_each_counter_finishes_its_dishes_and_owner_sees_who_did_what(cafe):  # noqa: F811
    owner = cafe["owner"]
    menu = client.get("/v1/admin/menu", headers=owner).json()
    first = menu["items"][0]
    drinks = client.post("/v1/admin/categories", json={"name": "Drinks"}, headers=owner).json()
    lassi = client.post(
        "/v1/admin/items",
        json={"category_id": drinks["id"], "name": "Lassi", "price_paise": 8000},
        headers=owner,
    ).json()
    for key, station in ((first["category_id"], "Tandoor"), (drinks["id"], "Drinks")):
        url = f"/v1/admin/categories/{key}/station"
        assert client.put(url, json={"station": station}, headers=owner).status_code == 204

    waiter = _waiter(cafe, "ravi")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=waiter)
    _, _, guest = _seat_guest(cafe)
    body = {
        "idempotency_key": uuid4().hex,
        "lines": [{"item_id": first["id"], "qty": 1}, {"item_id": lassi["id"], "qty": 2}],
    }
    order = client.post("/v1/orders", json=body, headers=guest).json()
    url = f"/v1/orders/{order['id']}"
    for status in ("accepted", "cooking"):
        client.patch(f"{url}/status", json={"status": status}, headers=owner)

    shown = client.get("/v1/kitchen/orders", headers=owner).json()[0]
    assert [line["station"] for line in shown["lines"]] == ["Tandoor", "Drinks"]
    assert (
        client.post(f"{url}/ready", json={"station": "Tandoor"}, headers=owner).status_code == 204
    )
    half = client.get("/v1/kitchen/orders", headers=owner).json()[0]
    assert half["status"] == "cooking"
    assert [line["ready"] for line in half["lines"]] == [True, False]
    client.post(f"{url}/ready", json={"station": "Drinks"}, headers=owner)
    assert client.get("/v1/kitchen/orders", headers=owner).json()[0]["status"] == "ready"
    client.post(f"/v1/waiter/tasks/order/{order['id']}/done", headers=waiter)

    assert client.get("/v1/admin/activity", headers=waiter).status_code == 403
    activity = client.get("/v1/admin/activity", headers=owner).json()
    done = {h["what"]: h["by"] for h in activity["happenings"]}
    assert done["Food served"] == "Ravi"
    assert "Food ready to serve" in done
    assert next(p for p in activity["staff"] if p["name"] == "Ravi")["done_today"] == 1
