import logging

from sqlalchemy.exc import SQLAlchemyError

from app.core.db import get_engine
from app.repositories.health import ping

log = logging.getLogger(__name__)


def database_is_up() -> bool:
    try:
        ping(get_engine())
    except SQLAlchemyError:
        log.exception("database health check failed")
        return False
    return True
