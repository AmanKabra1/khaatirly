from test_ordering_flow import _seat_guest, cafe, client, quiet  # noqa: F401


def _ring(guest, kind="water"):
    return client.post("/v1/requests", json={"kind": kind}, headers=guest)


def test_a_call_reaches_staff_once_and_can_be_finished(cafe):  # noqa: F811
    table, _, guest = _seat_guest(cafe)
    first = _ring(guest).json()
    assert _ring(guest).json()["id"] == first["id"]

    waiting = client.get("/v1/floor/requests", headers=cafe["owner"]).json()
    assert [(r["kind"], r["table"]) for r in waiting] == [("water", table["label"])]

    url = f"/v1/floor/requests/{first['id']}/done"
    assert client.post(url, headers=guest).status_code == 403
    assert client.post(url, headers=cafe["owner"]).status_code == 204
    assert client.get("/v1/guest/requests", headers=guest).json() == []


def test_closing_the_table_clears_calls_and_hides_wifi(cafe):  # noqa: F811
    table, _, guest = _seat_guest(cafe)
    client.put(
        "/v1/admin/wifi",
        headers=cafe["owner"],
        json={"wifi_name": "Cafe", "wifi_password": "chai-12345"},
    )
    assert client.get("/v1/guest/wifi", headers=guest).json()["wifi_password"] == "chai-12345"
    _ring(guest, "bill")

    client.post(f"/v1/floor/tables/{table['id']}/close", headers=cafe["owner"])

    assert client.get("/v1/floor/requests", headers=cafe["owner"]).json() == []
    assert client.get("/v1/guest/wifi", headers=guest).status_code == 401
    assert _ring(guest).status_code == 401
