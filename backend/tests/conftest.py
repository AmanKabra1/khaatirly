import pytest

from app.integrations import festivals

CALENDAR = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;VALUE=DATE:20270322
SUMMARY:Holi
END:VEVENT
END:VCALENDAR
"""


@pytest.fixture(autouse=True)
def no_internet_calendar(monkeypatch):
    """Tests never call Google."""
    monkeypatch.setattr(festivals, "_download", lambda country: CALENDAR)
    festivals._cache.clear()
