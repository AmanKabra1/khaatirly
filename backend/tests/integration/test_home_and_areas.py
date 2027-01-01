from test_ordering_flow import _bearer, _first_item, _order, _seat_guest, cafe, client, quiet  # noqa: F401
from test_split_bills_and_money import SETTINGS


def test_the_owners_own_taxes_are_added_after_the_discount(cafe):  # noqa: F811
    settings = {
        **SETTINGS,
        "discount_percent": 10,
        "extra_taxes": [{"name": "Packing", "percent": 2}],
    }
    client.put("/v1/admin/billing", json=settings, headers=cafe["owner"])
    _, _, guest = _seat_guest(cafe)
    order = _order(guest, _first_item(guest)["id"]).json()

    bill = client.post("/v1/guest/bill", headers=guest).json()
    taxable = order["total_paise"] - (order["total_paise"] * 10 + 50) // 100
    packing = (taxable * 200 + 5_000) // 10_000
    assert bill["extra_taxes"] == [{"name": "Packing", "percent": 2.0, "amount_paise": packing}]
    assert bill["total_paise"] == taxable + (taxable * 5 + 50) // 100 + packing
    assert [b["id"] for b in client.get("/v1/admin/bills", headers=cafe["owner"]).json()] == [
        bill["id"]
    ]


def test_a_table_can_be_moved_to_another_floor(cafe):  # noqa: F811
    added = {"label": "R1", "area": "Rooftop"}
    table = client.post("/v1/admin/tables", json=added, headers=cafe["owner"]).json()
    assert table["area"] == "Rooftop"
    url = f"/v1/admin/tables/{table['id']}/area"
    assert client.put(url, json={"area": "Garden"}, headers=cafe["owner"]).status_code == 204
    rows = client.get("/v1/floor/tables", headers=cafe["owner"]).json()
    assert next(t for t in rows if t["label"] == "R1")["area"] == "Garden"


def test_the_kitchen_login_cannot_see_or_take_money(cafe):  # noqa: F811
    cook = {"name": "Cook", "login": "cook", "pin": "246810", "role": "kitchen"}
    assert client.post("/v1/admin/staff", json=cook, headers=cafe["owner"]).status_code == 201
    login = {"restaurant_code": cafe["code"], "login": "cook", "pin": "246810"}
    headers = _bearer(client.post("/v1/auth/staff", json=login).json()["access_token"])
    assert client.get("/v1/kitchen/orders", headers=headers).status_code == 200
    assert client.get("/v1/floor/bills", headers=headers).status_code == 403
