"""Phone notifications, which arrive even when the app is closed or the screen is locked."""

import base64
import hashlib
import hmac
import json
import logging
from urllib.parse import urlsplit
from uuid import UUID

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from py_vapid import Vapid02
from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import tenant_session
from app.core.errors import Conflict
from app.models import (
    DiningTable,
    Order,
    PushSubscription,
    ServiceRequest,
    Staff,
    TableSession,
)
from app.schemas.push import Subscription

log = logging.getLogger(__name__)

# The browsers' own push services. Anything else could make this server call any address.
PUSH_HOSTS = (
    "fcm.googleapis.com",
    "push.services.mozilla.com",
    "web.push.apple.com",
    "notify.windows.com",
)
VIBRATE = {
    "approval": [500, 200, 500],
    "order": [200, 100, 200],
    "ready": [600],
    "call": [200, 100, 200, 100, 200],
    "money": [100, 50, 100, 50, 400],
    "test": [200],
}
P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def _private_key() -> ec.EllipticCurvePrivateKey:
    """Made from the server secret, so there is no extra key to set up when deploying."""
    seed = hmac.new(get_settings().jwt_secret.encode(), b"khaatirly-vapid", hashlib.sha256)
    return ec.derive_private_key(
        int.from_bytes(seed.digest(), "big") % (P256_ORDER - 1) + 1, ec.SECP256R1()
    )


def public_key() -> str:
    point = (
        _private_key()
        .public_key()
        .public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    )
    return base64.urlsafe_b64encode(point).rstrip(b"=").decode()


def subscribe(restaurant_id: UUID, staff_id: UUID, data: Subscription) -> None:
    url = urlsplit(data.endpoint)
    host = url.hostname or ""
    if url.scheme != "https" or not any(host == h or host.endswith("." + h) for h in PUSH_HOSTS):
        raise Conflict("This browser's notification service is not supported")
    with tenant_session(restaurant_id) as db:
        row = db.scalar(
            select(PushSubscription).where(PushSubscription.endpoint == data.endpoint)
        ) or PushSubscription(restaurant_id=restaurant_id, endpoint=data.endpoint)
        # A shared phone belongs to whoever signed in on it last.
        row.staff_id, row.p256dh, row.auth = staff_id, data.keys.p256dh, data.keys.auth
        db.add(row)


def unsubscribe(restaurant_id: UUID, staff_id: UUID, endpoint: str) -> None:
    with tenant_session(restaurant_id) as db:
        db.execute(
            delete(PushSubscription).where(
                PushSubscription.endpoint == endpoint, PushSubscription.staff_id == staff_id
            )
        )


def deliver(subscription: dict, message: str) -> bool:
    """False means this device is gone and should be forgotten."""
    origins = [o for o in get_settings().cors_origins if o.startswith("https://")]
    try:
        webpush(
            subscription,
            data=message,
            vapid_private_key=Vapid02(private_key=_private_key()),
            vapid_claims={"sub": origins[0] if origins else "mailto:admin@example.com"},
            ttl=3600,
            timeout=5,
            headers={"Urgency": "high"},
        )
    except WebPushException as error:
        status = error.response.status_code if error.response is not None else None
        log.warning("push failed with status %s", status)
        return status not in (404, 410)
    except Exception:
        # A notification must never break the order that caused it.
        log.warning("push failed", exc_info=True)
    return True


def _send(db: Session, staff_ids: list[UUID], kind: str, title: str, body: str, url: str) -> None:
    message = json.dumps(
        {"title": title, "body": body, "tag": kind, "url": url, "vibrate": VIBRATE[kind]}
    )
    rows = db.scalars(select(PushSubscription).where(PushSubscription.staff_id.in_(staff_ids)))
    for row in list(rows):
        target = {"endpoint": row.endpoint, "keys": {"p256dh": row.p256dh, "auth": row.auth}}
        if not deliver(target, message):
            db.delete(row)


def _by_role(db: Session, role: str) -> list[UUID]:
    return list(db.scalars(select(Staff.id).where(Staff.role == role)))


def _table(db: Session, session_id: UUID) -> str:
    return db.get_one(DiningTable, db.get_one(TableSession, session_id).table_id).label


def about_order(restaurant_id: UUID, order_id: UUID) -> None:
    """Tells whoever has to act on the order now."""
    with tenant_session(restaurant_id) as db:
        order = db.get(Order, order_id)
        if not order:
            return
        table = _table(db, order.session_id)
        dishes = ", ".join(f"{i.qty} \u00d7 {i.name_snapshot}" for i in order.items)
        if order.status == "pending":
            _send(
                db,
                _by_role(db, "owner"),
                "approval",
                f"Approve order, table {table}",
                dishes,
                "/owner",
            )
        elif order.status == "placed":
            _send(
                db,
                _by_role(db, "kitchen"),
                "order",
                f"New order, table {table}",
                dishes,
                "/kitchen",
            )
        elif order.status == "ready":
            ids = [order.waiter_id] if order.waiter_id else _by_role(db, "owner")
            url = "/waiter" if order.waiter_id else "/owner"
            _send(db, ids, "ready", f"Food ready, table {table}", dishes, url)


def about_calls(restaurant_id: UUID, session_id: UUID) -> None:
    """The bell or a payment choice: goes to the table's waiter, else the owner."""
    from app.services.dispatch import CALLS

    with tenant_session(restaurant_id) as db:
        row = db.scalar(
            select(ServiceRequest)
            .where(ServiceRequest.session_id == session_id, ServiceRequest.status == "open")
            .order_by(ServiceRequest.created_at.desc())
            .limit(1)
        )
        if not row:
            return
        kind = "money" if row.kind == "bill" else "call"
        ids = [row.waiter_id] if row.waiter_id else _by_role(db, "owner")
        url = "/waiter" if row.waiter_id else "/owner"
        _send(db, ids, kind, f"Table {_table(db, session_id)}: {CALLS[row.kind]}", "", url)


def test(restaurant_id: UUID, staff_id: UUID) -> None:
    with tenant_session(restaurant_id) as db:
        _send(db, [staff_id], "test", "Khaatirly", "Notifications work on this device", "/")
