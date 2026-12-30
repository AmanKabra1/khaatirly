from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url, pool_pre_ping=True, connect_args={"connect_timeout": 5}
    )


@contextmanager
def tenant_session(restaurant_id: UUID) -> Iterator[Session]:
    """One transaction that can only see the rows of one restaurant."""
    with Session(get_engine()) as session, session.begin():
        session.execute(
            text("SELECT set_config('app.restaurant_id', :rid, true)"),
            {"rid": str(restaurant_id)},
        )
        yield session
