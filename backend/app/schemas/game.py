from uuid import UUID

from pydantic import BaseModel, Field


class Join(BaseModel):
    nickname: str = Field(min_length=1, max_length=16, pattern=r"^[^\n\r<>]*\S[^\n\r<>]*$")


class Guess(BaseModel):
    round_id: UUID
    item_id: UUID


class Score(BaseModel):
    nickname: str
    points: int
    you: bool


class Choice(BaseModel):
    id: UUID
    name: str


class GameState(BaseModel):
    joined: bool
    round_id: UUID | None = None
    seconds_left: int = 0
    clues: list[str] = []
    choices: list[Choice] = []
    guessed: bool = False
    points_won: int = 0
    answer: str | None = None
    scores: list[Score] = []
