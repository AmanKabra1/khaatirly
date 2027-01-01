from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core import security
from app.core.db import tenant_session
from app.core.errors import Conflict, SignInFailed
from app.core.security import Principal, RateLimit
from app.models import RefreshToken, Restaurant, Staff
from app.repositories import staff as staff_repo
from app.repositories.lookup import restaurant_for
from app.schemas.auth import Profile, ProfileChange, Tokens

REFRESH_LIFE = timedelta(days=14)
attempts = RateLimit(tries=8, seconds=60)
# Checked when there is no such user, so both failures take the same time.
_DUMMY_HASH = security.hash_secret("no-such-user")


def _tokens(db: Session, member: Staff) -> Tokens:
    restaurant = db.get_one(Restaurant, member.restaurant_id)
    refresh = security.new_refresh_token(member.restaurant_id)
    staff_repo.save_refresh(
        db,
        RefreshToken(
            restaurant_id=member.restaurant_id,
            staff_id=member.id,
            digest=security.token_digest(refresh),
            expires_at=datetime.now(UTC) + REFRESH_LIFE,
        ),
    )
    principal = Principal(member.restaurant_id, member.id, member.role)
    return Tokens(
        access_token=security.issue_token(principal),
        refresh_token=refresh,
        role=member.role,
        name=member.name,
        restaurant_name=restaurant.name,
        restaurant_code=restaurant.slug,
    )


def _sign_in(restaurant_id: UUID | None, login: str, secret: str, owner: bool) -> Tokens:
    failed = SignInFailed("Wrong sign-in details")
    if restaurant_id is None:
        security.verify_secret(secret, _DUMMY_HASH)
        raise failed
    with tenant_session(restaurant_id) as db:
        member = staff_repo.by_login(db, login)
        hashed = member.secret_hash if member else _DUMMY_HASH
        if not security.verify_secret(secret, hashed) or not member:
            raise failed
        if (member.role == "owner") != owner:
            raise failed
        return _tokens(db, member)


def sign_in_owner(email: str, password: str) -> Tokens:
    email = email.strip().lower()
    attempts.check(f"owner:{email}")
    return _sign_in(restaurant_for("owner", email), email, password, owner=True)


def sign_in_staff(code: str, login: str, pin: str) -> Tokens:
    code, login = code.strip().lower(), login.strip().lower()
    attempts.check(f"staff:{code}:{login}")
    return _sign_in(restaurant_for("slug", code), login, pin, owner=False)


def refresh(token: str) -> Tokens:
    failed = SignInFailed("Please sign in again")
    try:
        restaurant_id = UUID(token.split(".", 1)[0])
    except ValueError as error:
        raise failed from error
    with tenant_session(restaurant_id) as db:
        staff_id = staff_repo.take_refresh(db, security.token_digest(token), datetime.now(UTC))
        member = staff_repo.by_id(db, staff_id) if staff_id else None
        if not member:
            raise failed
        return _tokens(db, member)


def _profile(db: Session, member: Staff) -> Profile:
    restaurant = db.get_one(Restaurant, member.restaurant_id)
    return Profile(
        name=member.name,
        role=member.role,
        login=member.login,
        phone=member.phone,
        restaurant_name=restaurant.name,
        restaurant_code=restaurant.slug,
    )


def profile(who: Principal) -> Profile:
    with tenant_session(who.restaurant_id) as db:
        return _profile(db, db.get_one(Staff, who.subject))


CHANGES_KEPT = 10


def _note_changes(member: Staff, before: dict[str, str]) -> None:
    """Remembers what a staff member changed, so the owner who made the profile can see it."""
    now = datetime.now(UTC).isoformat()
    made = [
        {"field": field, "old": old, "new": getattr(member, field), "at": now}
        for field, old in before.items()
        if getattr(member, field) != old
    ]
    if made:
        member.changes = [*member.changes, *made][-CHANGES_KEPT:]


def change_profile(who: Principal, data: ProfileChange) -> Profile:
    with tenant_session(who.restaurant_id) as db:
        member = db.get_one(Staff, who.subject)
        before = {"name": member.name, "phone": member.phone}
        member.name = data.name.strip() or member.name
        if data.phone is not None:
            member.phone = data.phone.strip()
        if who.role != "owner":
            _note_changes(member, before)
        if who.role == "owner" and data.restaurant_name:
            db.get_one(Restaurant, who.restaurant_id).name = data.restaurant_name.strip()
        db.flush()
        return _profile(db, member)


def change_secret(who: Principal, current: str, new: str) -> Tokens:
    """A new password or PIN signs out every other device."""
    attempts.check(f"secret:{who.subject}")
    if who.role == "owner" and len(new) < 10:
        raise Conflict("Use a password of 10 characters or more")
    if who.role != "owner" and not (len(new) == 6 and new.isdigit()):
        raise Conflict("The PIN is 6 digits")
    with tenant_session(who.restaurant_id) as db:
        member = db.get_one(Staff, who.subject)
        if not security.verify_secret(current, member.secret_hash):
            raise Conflict("The current password or PIN is wrong")
        member.secret_hash = security.hash_secret(new)
        staff_repo.forget_refresh_tokens(db, member.id)
        return _tokens(db, member)
