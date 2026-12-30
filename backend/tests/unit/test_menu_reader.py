import json

import httpx
import pytest

from app.core.errors import TooManyTries
from app.integrations import menu_reader

ROW = {"category": "Soups", "name": "Tomato", "price_rupees": 120, "diet": "veg", "description": ""}


def _reply(monkeypatch, status=200, content="", finish="stop"):
    body = {"choices": [{"finish_reason": finish, "message": {"content": content}}]}
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **_: httpx.Response(status, json=body, request=httpx.Request("POST", url)),
    )


def test_groq_keeps_good_rows_and_skips_bad_ones(monkeypatch):
    _reply(monkeypatch, content=json.dumps({"items": [ROW, {"name": "broken"}]}))
    assert [i.name for i in menu_reader._read_with_groq("image/jpeg", "x")] == ["Tomato"]


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        ({"status": 429}, TooManyTries),
        ({"status": 500}, menu_reader.ReaderFailed),
        ({"content": "not json"}, menu_reader.ReaderFailed),
        ({"content": "{}", "finish": "length"}, menu_reader.ReaderFailed),
    ],
)
def test_groq_failures_become_clear_errors(monkeypatch, reply, error):
    _reply(monkeypatch, **reply)
    with pytest.raises(error):
        menu_reader._read_with_groq("image/jpeg", "x")
