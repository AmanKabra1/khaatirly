from pydantic import BaseModel, Field


class OwnerLogin(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


class KitchenLogin(BaseModel):
    restaurant_code: str = Field(max_length=60)
    login: str = Field(max_length=60)
    pin: str = Field(max_length=20)


class Refresh(BaseModel):
    refresh_token: str = Field(max_length=200)


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    role: str
    name: str
    restaurant_name: str
    restaurant_code: str


class Profile(BaseModel):
    name: str
    role: str
    login: str
    phone: str
    restaurant_name: str
    restaurant_code: str


class ProfileChange(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    # Left out means unchanged; empty removes it.
    phone: str | None = Field(default=None, pattern=r"^(\+?[0-9][0-9 ]{5,14})?$")
    # Only the owner may rename the restaurant.
    restaurant_name: str | None = Field(default=None, min_length=1, max_length=80)


class SecretChange(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(min_length=6, max_length=200)
