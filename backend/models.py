"""Database tables.

Only the raw facts are stored: the answer and each guessed word. Per-letter
feedback and the max guess count are derived from them (see game_logic.py),
so they can never go out of sync.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

from game_logic import GameStatus


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Game(SQLModel, table=True):
    __tablename__ = "games"

    # Random UUIDs can't be guessed, so players can't open each other's games.
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    answer: str
    word_length: int
    # Stored (not derived) so "list in-progress games" is a simple query.
    status: GameStatus = Field(default=GameStatus.IN_PROGRESS)
    created_at: datetime = Field(default_factory=_utc_now)

    guesses: list["Guess"] = Relationship(
        back_populates="game",
        sa_relationship_kwargs={
            "order_by": "Guess.position",
            "cascade": "all, delete-orphan",
        },
    )


class Guess(SQLModel, table=True):
    __tablename__ = "guesses"
    # One guess per position per game: blocks duplicate submissions.
    __table_args__ = (UniqueConstraint("game_id", "position"),)

    id: int | None = Field(default=None, primary_key=True)
    game_id: uuid.UUID = Field(foreign_key="games.id", index=True)
    position: int  # 1 = first guess
    word: str

    game: Game | None = Relationship(back_populates="guesses")
