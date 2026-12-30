import hashlib
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error

from app.core.config import get_settings
from app.core.errors import SignInFailed, TooManyTries

_hasher = PasswordHasher()
STAFF_TOKEN_LIFE = timedelta(minutes=30)
GUEST_TOKEN_LIFE = timedelta(hours=6)


def hash_secret(secret: str) -> str:
    return _hasher.hash(secret)


def verify_secret(secret: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, secret)
    except Argon2Error:
        return False


@dataclass(frozen=True)
class Principal:
    """Who is calling. For a guest, subject is the table session."""

    restaurant_id: UUID
    subject: UUID
    role: str


def issue_token(principal: Principal) -> str:
    life = GUEST_TOKEN_LIFE if principal.role == "guest" else STAFF_TOKEN_LIFE
    claims = {
        "rid": str(principal.restaurant_id),
        "sub": str(principal.subject),
        "role": principal.role,
        "exp": datetime.now(UTC) + life,
    }
    return jwt.encode(claims, get_settings().jwt_secret, algorithm="HS256")


def read_token(token: str) -> Principal:
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
        return Principal(UUID(claims["rid"]), UUID(claims["sub"]), claims["role"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as error:
        raise SignInFailed("Please sign in again") from error


def new_refresh_token(restaurant_id: UUID) -> str:
    return f"{restaurant_id}.{secrets.token_urlsafe(32)}"


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class RateLimit:
    """In memory, so per server process. Enough for one instance."""

    def __init__(self, tries: int, seconds: int) -> None:
        self.tries, self.seconds = tries, seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and hits[0] <= now - self.seconds:
            hits.popleft()
        if len(hits) >= self.tries:
            raise TooManyTries("Too many tries. Wait a minute and try again")
        hits.append(now)
