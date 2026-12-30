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
