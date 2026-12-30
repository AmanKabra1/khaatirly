"""Tells open screens that something changed. They then fetch the data again."""

import logging
from uuid import UUID

import httpx

from app.core.config import get_settings

log = logging.getLogger(__name__)


def publish(restaurant_id: UUID, event: str, session_id: UUID | None = None) -> None:
    settings = get_settings()
    body = {"type": event, "session_id": str(session_id) if session_id else None}
    try:
        httpx.post(
            f"{settings.hub_url}/publish/{restaurant_id}",
            json=body,
            headers={"x-publish-secret": settings.hub_publish_secret},
            timeout=2,
        ).raise_for_status()
    except httpx.HTTPError as error:
        # Screens also refresh on a timer, so a missed event only delays them.
        log.warning("live hub unreachable: %s", error)
