from fastapi import APIRouter

from app.api.deps import Member
from app.schemas.auth import (
    KitchenLogin,
    OwnerLogin,
    Profile,
    ProfileChange,
    Refresh,
    SecretChange,
    Tokens,
)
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


@router.get("/me", response_model=Profile)
def me(who: Member):
    return auth.profile(who)


@router.put("/me", response_model=Profile)
def change_me(body: ProfileChange, who: Member):
    return auth.change_profile(who, body)


@router.put("/me/secret", response_model=Tokens)
def change_secret(body: SecretChange, who: Member):
    return auth.change_secret(who, body.current, body.new)
