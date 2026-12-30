from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import RefreshToken, Staff


def by_login(db: Session, login: str) -> Staff | None:
    return db.scalar(select(Staff).where(Staff.login == login))


def by_id(db: Session, staff_id: UUID) -> Staff | None:
    return db.get(Staff, staff_id)


def all_staff(db: Session) -> list[Staff]:
    return list(db.scalars(select(Staff).order_by(Staff.role, Staff.name)))


def save_refresh(db: Session, token: RefreshToken) -> None:
    db.add(token)


def take_refresh(db: Session, digest: str, now: datetime) -> UUID | None:
    """Deletes the token so it works only once. Returns its owner if still valid."""
    row = db.execute(
        delete(RefreshToken)
        .where(RefreshToken.digest == digest)
        .returning(RefreshToken.staff_id, RefreshToken.expires_at)
    ).first()
    return row.staff_id if row and row.expires_at > now else None


def forget_refresh_tokens(db: Session, staff_id: UUID) -> None:
    db.execute(delete(RefreshToken).where(RefreshToken.staff_id == staff_id))
