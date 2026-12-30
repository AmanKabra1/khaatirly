from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.menu import MAX_PRICE, Diet


class ReadRequest(BaseModel):
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    data: str = Field(min_length=20, max_length=7_000_000)  # base64, about 5 MB of image


class DraftItem(BaseModel):
    """What the reader found. The owner checks it before it is saved."""

    category: str
    name: str
    price_rupees: float | None
    diet: Diet
    description: str


class DraftMenu(BaseModel):
    items: list[DraftItem]


class ReaderStatus(BaseModel):
    provider: Literal["groq", "claude"] | None


class NewItem(BaseModel):
    category: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=80)
    price_paise: int = Field(ge=0, le=MAX_PRICE)
    diet: Diet
    description: str = Field(default="", max_length=300)


class ImportRequest(BaseModel):
    items: list[NewItem] = Field(min_length=1, max_length=300)


class ImportResult(BaseModel):
    added: int
    skipped: list[str]
