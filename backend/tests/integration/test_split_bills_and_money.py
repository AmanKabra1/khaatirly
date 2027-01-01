from uuid import uuid4

from sqlalchemy import create_engine, text
from test_ordering_flow import _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401

from app.core.config import get_settings

SETTINGS = {
    "gst_type": "regular",
    "gst_rate": 5,
    "gstin": "",
    "upi_id": "",
    "discount_percent": 0,
    "discount_min_paise": 0,
    "games_on": True,
}


def _serve(cafe, order_id):  # noqa: F811
    for status in ("accepted", "cooking", "ready", "served"):
        url = f"/v1/orders/{order_id}/status"
        client.patch(url, json={"status": status}, headers=cafe["owner"])


def _collect(cafe, bill, method):  # noqa: F811
    url = f"/v1/floor/bills/{bill['id']}/paid"
    return client.post(url, json={"method": method}, headers=cafe["owner"])


def test_two_phones_at_one_table_share_one_bill(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    dish = _first_item(guest)["id"]
    first = _order(guest, dish, qty=1, visitor=uuid4().hex).json()
    second = _order(guest, dish, qty=3, visitor=uuid4().hex).json()
    _serve(cafe, first["id"])
    _serve(cafe, second["id"])

    bill = client.post("/v1/guest/bill", json={"name": "Asha"}, headers=guest).json()
    total = first["total_paise"] + second["total_paise"]
    assert bill["subtotal_paise"] == total
    assert [line["qty"] for line in bill["lines"]] == [4]
    again = client.post("/v1/guest/bill", json={"name": "Neel"}, headers=guest).json()
    assert (again["id"], again["payer"]) == (bill["id"], "Asha")

    assert _collect(cafe, bill, "cash").status_code == 204
    assert client.get("/v1/guest/orders", headers=guest).status_code == 401
    assert client.get("/v1/guest/bill", headers=guest).json()["status"] == "paid"

    month = client.get("/v1/admin/money", headers=cafe["owner"]).json()
    assert month["income_paise"] == total
    assert [(r["started_by"], r["method"], r["received_by"]) for r in month["bills"]] == [
        ("Asha", "cash", "Owner")
    ]


def test_an_old_receipt_is_not_shown_again(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    order = _order(guest, _first_item(guest)["id"]).json()
    _serve(cafe, order["id"])
    bill = client.post("/v1/guest/bill", headers=guest).json()
    _collect(cafe, bill, "cash")

    owner = create_engine(get_settings().migration_database_url)
    with owner.begin() as db:
        db.execute(
            text("update bill set paid_at = paid_at - interval '2 hours' where id = :id"),
            {"id": bill["id"]},
        )
    assert client.get("/v1/guest/bill", headers=guest).json() is None


def test_the_owners_discount_stays_when_more_food_is_ordered(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    dish = _first_item(guest)["id"]
    _order(guest, dish)
    table = client.get("/v1/floor/tables", headers=cafe["owner"]).json()[0]
    made = {"table_id": table["id"], "discount_percent": 20}
    assert client.post("/v1/admin/bills", json=made, headers=cafe["owner"]).status_code == 201

    _order(guest, dish)
    bill = client.post("/v1/guest/bill", headers=guest).json()
    assert bill["discount_percent"] == 20
    assert bill["discount_paise"] == (bill["subtotal_paise"] * 20 + 50) // 100


def test_new_tax_settings_update_the_unpaid_bill(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    order = _order(guest, _first_item(guest)["id"]).json()
    old = client.post("/v1/guest/bill", headers=guest).json()
    assert old["gst_rate"] == 0

    client.put("/v1/admin/billing", json=SETTINGS, headers=cafe["owner"])
    new = client.get("/v1/guest/bill", headers=guest).json()
    assert new["number"] != old["number"]
    assert new["gst_rate"] == 5
    assert new["cgst_paise"] + new["sgst_paise"] == (order["total_paise"] * 5 + 50) // 100


def test_expenses_and_the_calendar(cafe):  # noqa: F811
    today = client.get("/v1/admin/money", headers=cafe["owner"]).json()["today"]
    spent = {"day": today, "title": "Vegetables", "kind": "market", "amount_paise": 50_000}
    row = client.post("/v1/admin/expenses", json=spent, headers=cafe["owner"]).json()
    booking = {"day": today, "title": "Sharma party", "kind": "booking", "full_day": True}
    assert client.post("/v1/admin/events", json=booking, headers=cafe["owner"]).status_code == 201
    assert client.post("/v1/admin/events", json=booking, headers=cafe["owner"]).status_code == 409

    month = client.get("/v1/admin/money", headers=cafe["owner"]).json()
    assert month["spend_paise"] == 50_000
    assert month["days"] == [{"day": today, "income_paise": 0, "spend_paise": 50_000}]
    coming = client.get("/v1/floor/events", headers=cafe["owner"]).json()
    assert [e["title"] for e in coming] == ["Sharma party"]

    gone = client.delete(f"/v1/admin/expenses/{row['id']}", headers=cafe["owner"])
    assert gone.status_code == 204
    _, _, guest = _seat_guest(cafe)
    assert client.get("/v1/admin/money", headers=guest).status_code == 403


def test_a_table_left_without_ordering_starts_fresh(cafe):  # noqa: F811
    table = client.get("/v1/floor/tables", headers=cafe["owner"]).json()[0]
    scan = {"qr_token": table["qr_token"], "pin": table["card_pin"]}
    earlier = {
        "Authorization": f"Bearer {client.post('/v1/guest/sessions', json=scan).json()['token']}"
    }
    with create_engine(get_settings().migration_database_url).begin() as db:
        db.execute(
            text(
                "UPDATE table_session SET created_at = now() - interval '2 hours' "
                "WHERE restaurant_id = :r"
            ),
            {"r": cafe["id"]},
        )
    assert client.post("/v1/guest/sessions", json=scan).status_code == 200
    assert client.get("/v1/guest/orders", headers=earlier).status_code == 401
