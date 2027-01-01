from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.db import tenant_session
from app.core.errors import NotAllowed, SignInFailed
from app.core.security import Principal, read_token
from app.repositories import staff as staff_repo

bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def require(*roles: str):
    def dependency(credentials: Credentials) -> Principal:
        if not credentials:
            raise SignInFailed("Please sign in")
        principal = read_token(credentials.credentials)
        if principal.role not in roles:
            raise NotAllowed("You cannot do this")
        if principal.role != "guest":
            # A removed staff member loses access at once.
            with tenant_session(principal.restaurant_id) as db:
                if not staff_repo.by_id(db, principal.subject):
                    raise SignInFailed("Please sign in again")
        return principal

    return dependency


Owner = Annotated[Principal, Depends(require("owner"))]
Kitchen = Annotated[Principal, Depends(require("owner", "kitchen"))]
Waiter = Annotated[Principal, Depends(require("waiter"))]
Member = Annotated[Principal, Depends(require("owner", "kitchen", "waiter"))]
Guest = Annotated[Principal, Depends(require("guest"))]
