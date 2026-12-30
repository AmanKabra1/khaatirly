"""Needs the local database: docker compose up, then alembic upgrade head."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_engine, tenant_session
from app.models import DiningTable, Restaurant


@pytest.fixture
def two_restaurants():
    owner = create_engine(get_settings().migration_database_url)
    ids = [uuid4(), uuid4()]
    with Session(owner) as session, session.begin():
        for rid in ids:
            session.add(Restaurant(id=rid, name="Test", slug=f"test-{rid}"))
        session.flush()
        for rid in ids:
            session.add(DiningTable(restaurant_id=rid, label="T1", qr_token=f"qr-{rid}"))
    yield ids
    with Session(owner) as session, session.begin():
        session.execute(delete(DiningTable).where(DiningTable.restaurant_id.in_(ids)))
        session.execute(delete(Restaurant).where(Restaurant.id.in_(ids)))


def test_a_restaurant_sees_only_its_own_rows(two_restaurants):
    mine, _ = two_restaurants

    with tenant_session(mine) as session:
        tables = session.scalars(select(DiningTable)).all()
        restaurants = session.scalars(select(Restaurant)).all()

        assert [t.restaurant_id for t in tables] == [mine]
        assert [r.id for r in restaurants] == [mine]


def test_a_restaurant_cannot_write_into_another(two_restaurants):
    mine, other = two_restaurants

    with (
        pytest.raises(ProgrammingError, match="row-level security"),
        tenant_session(mine) as session,
    ):
        session.add(DiningTable(restaurant_id=other, label="X", qr_token=f"x-{other}"))


def test_no_restaurant_selected_means_no_rows(two_restaurants):
    with tenant_session(two_restaurants[0]):
        pass  # the setting must not leak into the next transaction on a pooled connection

    with Session(get_engine()) as session:
        assert session.scalars(select(DiningTable)).all() == []
