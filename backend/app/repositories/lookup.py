"""Finds the restaurant before row-level security has one selected."""

from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import get_engine


def restaurant_for(kind: Literal["slug", "owner", "qr"], value: str) -> UUID | None:
    with Session(get_engine()) as session:
        return session.scalar(text(f"SELECT restaurant_for_{kind}(:value)"), {"value": value})
