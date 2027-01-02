"""The bell: water, the bill, help. And the Wi-Fi details shown to seated guests."""

from datetime import UTC, datetime
from uuid import UUID

from app.core.db import tenant_session
from app.core.errors import NotFound
from app.core.security import RateLimit
from app.models import Restaurant, ServiceRequest, Staff
from app.repositories import service as service_repo
from app.schemas.service import RequestKind, RequestOut, Wifi
from app.services.ordering import require_open_session

rings = RateLimit(tries=12, seconds=60)


def _out(row: ServiceRequest, table: str | None = None) -> RequestOut:
    return RequestOut(
        id=row.id,
        kind=row.kind,
        created_at=row.created_at,
        table=table,
        waiter=row.waiter.name if row.waiter else None,
    )


def ring(restaurant_id: UUID, session_id: UUID, kind: RequestKind) -> RequestOut:
    with tenant_session(restaurant_id) as db:
        # Locks the table session, so two taps at once cannot both insert.
        require_open_session(db, session_id)
        for row in service_repo.open_for_session(db, session_id):
            if row.kind == kind:
                return _out(row)
        rings.check(str(session_id))
        row = ServiceRequest(restaurant_id=restaurant_id, session_id=session_id, kind=kind)
        db.add(row)
        db.flush()
        return _out(row)


def mine(restaurant_id: UUID, session_id: UUID) -> list[RequestOut]:
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
        return [_out(row) for row in service_repo.open_for_session(db, session_id)]


def waiting(restaurant_id: UUID) -> list[RequestOut]:
    with tenant_session(restaurant_id) as db:
        return [_out(row, table) for row, table in service_repo.open_with_tables(db)]


def done(restaurant_id: UUID, request_id: UUID, staff_id: UUID) -> UUID:
    """Returns the table session, so its phones can be told."""
    with tenant_session(restaurant_id) as db:
        row = db.get(ServiceRequest, request_id)
        if not row:
            raise NotFound("Request not found")
        row.status = "done"
        member = db.get(Staff, staff_id)
        row.done_by = member.name if member else None
        row.done_at = datetime.now(UTC)
        return row.session_id


def wifi(restaurant_id: UUID) -> Wifi:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        return Wifi(wifi_name=row.wifi_name or "", wifi_password=row.wifi_password or "")


def guest_wifi(restaurant_id: UUID, session_id: UUID) -> Wifi:
    """Only for a table that is still open, not for someone who has left."""
    with tenant_session(restaurant_id) as db:
        require_open_session(db, session_id)
    return wifi(restaurant_id)


def save_wifi(restaurant_id: UUID, data: Wifi) -> Wifi:
    with tenant_session(restaurant_id) as db:
        row = db.get_one(Restaurant, restaurant_id)
        row.wifi_name = data.wifi_name.strip() or None
        row.wifi_password = data.wifi_password.strip() or None
    return wifi(restaurant_id)
