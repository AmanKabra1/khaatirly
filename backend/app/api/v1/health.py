from fastapi import APIRouter, Response

from app.schemas.health import Health
from app.services.health import database_is_up

router = APIRouter()


@router.get("/health", response_model=Health)
def health(response: Response) -> Health:
    if database_is_up():
        return Health(status="ok", database="up")
    response.status_code = 503
    return Health(status="degraded", database="down")
