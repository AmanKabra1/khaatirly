"""Festivals and public holidays from Google's public calendars. No key is needed."""

import logging
import time
from datetime import date

import httpx

log = logging.getLogger(__name__)

CALENDARS = {
    "india": "en.indian",
    "usa": "en.usa",
    "uk": "en.uk",
    "uae": "en.ae",
    "canada": "en.canadian",
    "australia": "en.australian",
    "singapore": "en.singapore",
}
URL = "https://calendar.google.com/calendar/ical/{}%23holiday%40group.v.calendar.google.com/public/basic.ics"
KEEP = 24 * 60 * 60
RETRY = 10 * 60
# country -> (when to fetch again, the days)
_cache: dict[str, tuple[float, list[tuple[date, str]]]] = {}


def parse(text: str) -> list[tuple[date, str]]:
    days, day, name = [], None, None
    # A long line continues on the next one, which starts with a space.
    for line in text.replace("\r\n ", "").replace("\r", "").split("\n"):
        key, _, value = line.partition(":")
        if key.startswith("DTSTART"):
            day = date(int(value[:4]), int(value[4:6]), int(value[6:8]))
        elif key == "SUMMARY":
            name = value.replace("\\,", ",").replace("\\;", ";")
        elif line == "END:VEVENT":
            if day and name:
                days.append((day, name))
            day = name = None
    return sorted(set(days))


def _download(country: str) -> str:
    response = httpx.get(URL.format(CALENDARS[country]), timeout=5, follow_redirects=True)
    response.raise_for_status()
    return response.text


def between(country: str, first: date, last: date) -> list[tuple[date, str]]:
    """The named days from first to last. The calendar still works if Google does not answer."""
    again, days = _cache.get(country, (0.0, []))
    if time.monotonic() >= again:
        try:
            days = parse(_download(country))
            again = time.monotonic() + KEEP
        except (httpx.HTTPError, KeyError, ValueError):
            log.warning("could not load festivals for %s", country, exc_info=True)
            again = time.monotonic() + RETRY
        _cache[country] = (again, days)
    return [(day, name) for day, name in days if first <= day <= last]
