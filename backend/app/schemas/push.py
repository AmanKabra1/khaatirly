from pydantic import BaseModel, Field


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=20, max_length=200)
    auth: str = Field(min_length=8, max_length=100)


class Subscription(BaseModel):
    endpoint: str = Field(max_length=600)
    keys: PushKeys


class Endpoint(BaseModel):
    endpoint: str = Field(max_length=600)


class PublicKey(BaseModel):
    key: str
