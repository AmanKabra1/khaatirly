from test_ordering_flow import _seat_guest, cafe, client, quiet  # noqa: F401

from app.integrations import menu_reader
from app.schemas.menu_import import DraftItem
from app.services import menu_import

PHOTO = {"media_type": "image/jpeg", "data": "a" * 40}


def _item(name, category="Starters", price=12000):
    return {"category": category, "name": name, "price_paise": price, "diet": "veg"}


def test_publish_adds_new_items_and_keeps_existing_ones(cafe):  # noqa: F811
    body = {"items": [_item("Paneer Tikka", price=1), _item("Gulab Jamun", "Sweets")]}

    result = client.post("/v1/admin/menu-import/publish", json=body, headers=cafe["owner"])
    assert result.json() == {"added": 1, "skipped": ["Paneer Tikka"]}

    menu = client.get("/v1/admin/menu", headers=cafe["owner"]).json()
    prices = {i["name"]: i["price_paise"] for i in menu["items"]}
    assert prices["Paneer Tikka"] == 24000
    assert "Sweets" in [c["name"] for c in menu["categories"]]


def test_only_the_owner_can_publish(cafe):  # noqa: F811
    _, _, guest = _seat_guest(cafe)
    body = {"items": [_item("Free Food", price=0)]}
    assert client.post("/v1/admin/menu-import/publish", json=body, headers=guest).status_code == 403


def test_ai_reading_needs_a_key(cafe, monkeypatch):  # noqa: F811
    monkeypatch.setattr(menu_import, "ai_available", lambda: False)
    reply = client.post("/v1/admin/menu-import/read", json=PHOTO, headers=cafe["owner"])
    assert reply.status_code == 409


def test_ai_reading_returns_drafts_without_saving(cafe, monkeypatch):  # noqa: F811
    draft = DraftItem(
        category="Soups", name="Tomato", price_rupees=None, diet="veg", description=""
    )
    monkeypatch.setattr(menu_import, "ai_available", lambda: True)
    monkeypatch.setattr(menu_reader, "read_menu", lambda *_: [draft])

    reply = client.post("/v1/admin/menu-import/read", json=PHOTO, headers=cafe["owner"])

    assert reply.json()["items"][0]["price_rupees"] is None
    menu = client.get("/v1/admin/menu", headers=cafe["owner"]).json()
    assert "Tomato" not in [i["name"] for i in menu["items"]]


def test_an_emptied_category_can_be_deleted(cafe):  # noqa: F811
    owner = cafe["owner"]
    menu = client.get("/v1/admin/menu", headers=owner).json()
    category = menu["categories"][0]
    url = f"/v1/admin/categories/{category['id']}"
    assert client.delete(url, headers=owner).status_code == 409

    for item in menu["items"]:
        if item["category_id"] == category["id"]:
            client.delete(f"/v1/admin/items/{item['id']}", headers=owner)

    assert client.delete(url, headers=owner).status_code == 204
    after = client.get("/v1/admin/menu", headers=owner).json()
    assert category["id"] not in [c["id"] for c in after["categories"]]
