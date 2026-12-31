from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import DiningTable, ServiceRequest, TableSession


def open_for_session(db: Session, session_id: UUID) -> list[ServiceRequest]:
    query = select(ServiceRequest).where(
        ServiceRequest.session_id == session_id, ServiceRequest.status == "open"
    )
    return list(db.scalars(query.order_by(ServiceRequest.created_at)))


def open_with_tables(db: Session) -> list[tuple[ServiceRequest, str]]:
    query = (
        select(ServiceRequest, DiningTable.label)
        .join(TableSession, TableSession.id == ServiceRequest.session_id)
        .join(DiningTable, DiningTable.id == TableSession.table_id)
        .where(ServiceRequest.status == "open")
        .order_by(ServiceRequest.created_at)
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def finish_all(db: Session, session_id: UUID) -> None:
    db.execute(
        update(ServiceRequest).where(ServiceRequest.session_id == session_id).values(status="done")
    )
