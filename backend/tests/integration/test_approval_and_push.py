import json
from uuid import uuid4

from test_ordering_flow import _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401
from test_waiters import _waiter

from app.services import push

PHONE = {
    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM",
    "auth": "tBHItJI5svbpez7KI4CCXg",
}


def _subscribe(headers, name):
    body = {"endpoint": f"https://fcm.googleapis.com/fcm/send/{name}-{uuid4().hex}", "keys": PHONE}
    assert client.put("/v1/push/subscription", json=body, headers=headers).status_code == 204


def test_owner_approves_then_each_person_is_told_their_own_news(cafe, monkeypatch):  # noqa: F811
    sent = []

    def record(subscription, message):
        who = subscription["endpoint"].rsplit("/", 1)[1].split("-")[0]
        sent.append((who, json.loads(message)["tag"]))
        return True

    monkeypatch.setattr(push, "deliver", record)
    owner = cafe["owner"]
    service = client.get("/v1/admin/service", headers=owner).json()
    client.put("/v1/admin/service", json={**service, "approve_orders": True}, headers=owner)
    chef = {"name": "Chef", "login": "chef", "pin": "123456", "role": "kitchen"}
    client.post("/v1/admin/staff", json=chef, headers=owner)
    signed = client.post(
        "/v1/auth/staff", json={"restaurant_code": cafe["code"], "login": "chef", "pin": "123456"}
    )
    cook = {"Authorization": f"Bearer {signed.json()['access_token']}"}
    waiter = _waiter(cafe, "ravi")
    client.put("/v1/waiter/duty", json={"on_duty": True}, headers=waiter)
    for headers, name in ((owner, "owner"), (cook, "cook"), (waiter, "waiter")):
        _subscribe(headers, name)

    _, _, guest = _seat_guest(cafe)
    order = _order(guest, _first_item(guest)["id"]).json()
    assert order["status"] == "pending"
    assert sent == [("owner", "approval")]
    # Not the kitchen's or a waiter's work until the owner says yes.
    assert client.get("/v1/kitchen/orders", headers=cook).json() == []
    assert client.get("/v1/waiter/work", headers=waiter).json()["tasks"] == []
    assert client.get("/v1/floor/approvals", headers=cook).status_code == 403
    assert [o["id"] for o in client.get("/v1/floor/approvals", headers=owner).json()] == [
        order["id"]
    ]

    url = f"/v1/orders/{order['id']}/status"
    assert client.patch(url, json={"status": "placed"}, headers=cook).status_code == 403
    assert client.patch(url, json={"status": "placed"}, headers=owner).status_code == 204
    assert sent[-1] == ("cook", "order")
    for status in ("accepted", "cooking", "ready"):
        assert client.patch(url, json={"status": status}, headers=cook).status_code == 204
    assert sent[-1] == ("waiter", "ready")
    client.post("/v1/requests", json={"kind": "water"}, headers=guest)
    assert sent[-1] == ("waiter", "call")
    client.post("/v1/guest/bill/pay", json={"method": "cash"}, headers=guest)
    assert sent[-1] == ("waiter", "money")


def test_only_real_push_services_are_accepted(cafe):  # noqa: F811
    body = {"endpoint": "https://example.com/internal", "keys": PHONE}
    assert client.put("/v1/push/subscription", json=body, headers=cafe["owner"]).status_code == 409


def test_a_notification_is_encrypted_and_signed(monkeypatch):
    calls = []

    def fake_post(endpoint, data=None, headers=None, timeout=None, **_):
        calls.append((endpoint, data, headers))

        class Created:
            status_code = 201
            text = ""

        return Created()

    monkeypatch.setattr("pywebpush.requests.post", fake_post)
    target = {"endpoint": "https://fcm.googleapis.com/fcm/send/x", "keys": PHONE}
    assert push.deliver(target, '{"title": "secret words"}') is True
    assert len(calls) == 1
    assert b"secret words" not in calls[0][1]
    assert calls[0][2]["authorization"].startswith("vapid ")
