from datetime import datetime

from pydantic import BaseModel


class Happening(BaseModel):
    at: datetime
    table: str
    what: str
    by: str | None = None


class Person(BaseModel):
    name: str
    role: str
    on_duty: bool | None
    now: list[str]
    done_today: int


class Activity(BaseModel):
    staff: list[Person]
    happenings: list[Happening]
