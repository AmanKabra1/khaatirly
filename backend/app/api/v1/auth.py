from fastapi import APIRouter

from app.schemas.auth import KitchenLogin, OwnerLogin, Refresh, Tokens
from app.services import auth

router = APIRouter(prefix="/auth")


@router.post("/owner", response_model=Tokens)
def owner(body: OwnerLogin):
    return auth.sign_in_owner(body.email, body.password)


@router.post("/staff", response_model=Tokens)
def staff(body: KitchenLogin):
    return auth.sign_in_staff(body.restaurant_code, body.login, body.pin)


@router.post("/refresh", response_model=Tokens)
def refresh(body: Refresh):
    return auth.refresh(body.refresh_token)
