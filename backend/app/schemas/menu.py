from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Diet = Literal["veg", "nonveg", "egg", "jain"]
MAX_PRICE = 10_000_000  # paise, one lakh rupees


class Option(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    price_paise: int = Field(ge=0, le=MAX_PRICE)


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    position: int = Field(default=0, ge=0, le=999)


class CategoryOut(CategoryIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    station: str = ""


class ItemIn(BaseModel):
    category_id: UUID
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    price_paise: int = Field(ge=0, le=MAX_PRICE)
    diet: Diet = "veg"
    allergens: list[str] = Field(default=[], max_length=10)
    options: list[Option] = Field(default=[], max_length=15)
    sold_out: bool = False


class ItemOut(ItemIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class Menu(BaseModel):
    restaurant_name: str
    categories: list[CategoryOut]
    items: list[ItemOut]
