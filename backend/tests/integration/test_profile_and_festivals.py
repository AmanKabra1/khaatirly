from test_ordering_flow import _bearer, cafe, client, quiet  # noqa: F401


def test_festivals_are_on_the_calendar_by_themselves(cafe):  # noqa: F811
    month = client.get("/v1/admin/money?month=2027-03", headers=cafe["owner"]).json()
    assert month["festivals"] == [{"day": "2027-03-22", "name": "Holi"}]
    url = "/v1/admin/calendar"
    assert client.put(url, json={"country": "uk"}, headers=cafe["owner"]).status_code == 204
    assert client.get("/v1/admin/money", headers=cafe["owner"]).json()["country"] == "uk"


def test_each_person_can_see_and_change_their_own_details(cafe):  # noqa: F811
    cook = {"name": "Cook", "login": "cook", "pin": "246810", "role": "kitchen"}
    client.post("/v1/admin/staff", json=cook, headers=cafe["owner"])
    login = {"restaurant_code": cafe["code"], "login": "cook", "pin": "246810"}
    signed = client.post("/v1/auth/staff", json=login).json()
    headers = _bearer(signed["access_token"])

    changed = {"name": "Chef Sana", "restaurant_name": "Not allowed"}
    mine = client.put("/v1/auth/me", json=changed, headers=headers).json()
    assert (mine["name"], mine["role"]) == ("Chef Sana", "kitchen")
    assert mine["restaurant_name"] != "Not allowed"

    url = "/v1/auth/me/secret"
    wrong = {"current": "000000", "new": "135790"}
    assert client.put(url, json=wrong, headers=headers).status_code == 409
    right = {"current": "246810", "new": "135790"}
    assert client.put(url, json=right, headers=headers).status_code == 200
    assert client.post("/v1/auth/staff", json=login).status_code == 401
    old = {"refresh_token": signed["refresh_token"]}
    assert client.post("/v1/auth/refresh", json=old).status_code == 401


def test_the_owner_sees_what_staff_changed_but_not_their_pin(cafe):  # noqa: F811
    waiter = {"name": "Ravi", "login": "ravi", "pin": "246810", "role": "waiter"}
    client.post("/v1/admin/staff", json=waiter, headers=cafe["owner"])
    login = {"restaurant_code": cafe["code"], "login": "ravi", "pin": "246810"}
    headers = _bearer(client.post("/v1/auth/staff", json=login).json()["access_token"])

    def ravi():
        staff = client.get("/v1/admin/staff", headers=cafe["owner"]).json()
        return next(s for s in staff if s["login"] == "ravi")

    assert ravi()["changes"] == []
    changed = {"name": "Ravi K", "phone": "+91 98765 43210"}
    assert client.put("/v1/auth/me", json=changed, headers=headers).status_code == 200
    pin = {"current": "246810", "new": "135790"}
    assert client.put("/v1/auth/me/secret", json=pin, headers=headers).status_code == 200
    seen = ravi()
    assert (seen["name"], seen["phone"]) == ("Ravi K", "+91 98765 43210")
    assert sorted((c["field"], c["old"], c["new"]) for c in seen["changes"]) == [
        ("name", "Ravi", "Ravi K"),
        ("phone", "", "+91 98765 43210"),
    ]
    # Saving the same details again records nothing.
    client.put("/v1/auth/me", json=changed, headers=headers)
    assert len(ravi()["changes"]) == 2
    bad = {"name": "Ravi K", "phone": "call me"}
    assert client.put("/v1/auth/me", json=bad, headers=headers).status_code == 422
