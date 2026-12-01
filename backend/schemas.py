"""API request and response shapes (what clients send and receive).

Kept separate from the database tables in models.py so the API can hide the
answer and add derived fields like feedback and guesses remaining.
"""

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from game_logic import (
    MAX_WORD_LENGTH,
    MIN_WORD_LENGTH,
    GameStatus,
    LetterStatus,
    max_guesses,
    score_guess,
)
from models import Game


# --- Requests ---


class CreateGameRequest(BaseModel):
    word_length: int = Field(
        default=5,
        ge=MIN_WORD_LENGTH,
        le=MAX_WORD_LENGTH,
        description=f"Letters in the answer ({MIN_WORD_LENGTH}-{MAX_WORD_LENGTH})",
    )


class GuessRequest(BaseModel):
    guess: str = Field(description="The guessed word (case-insensitive)", examples=["CRANE"])


# --- Responses ---


class LetterFeedback(BaseModel):
    letter: str
    status: LetterStatus


class GuessResult(BaseModel):
    word: str
    feedback: list[LetterFeedback]


class GameState(BaseModel):
    id: uuid.UUID
    word_length: int
    max_guesses: int
    guesses_remaining: int
    status: GameStatus
    guesses: list[GuessResult]
    answer: str | None = Field(description="Only revealed once the game is won or lost")
    created_at: datetime

    @classmethod
    def from_game(cls, game: Game) -> "GameState":
        allowed = max_guesses(game.word_length)
        is_over = game.status != GameStatus.IN_PROGRESS
        return cls(
            id=game.id,
            word_length=game.word_length,
            max_guesses=allowed,
            guesses_remaining=allowed - len(game.guesses),
            status=game.status,
            guesses=[
                GuessResult(
                    word=g.word,
                    feedback=[
                        LetterFeedback(letter=letter, status=status)
                        for letter, status in zip(g.word, score_guess(g.word, game.answer))
                    ],
                )
                for g in game.guesses
            ],
            answer=game.answer if is_over else None,
            created_at=_as_utc(game.created_at),
        )


class GameSummary(BaseModel):
    """A lightweight row for the game list (no per-guess feedback)."""

    id: uuid.UUID
    word_length: int
    status: GameStatus
    guesses_used: int
    max_guesses: int
    answer: str | None = Field(description="Only revealed once the game is won or lost")
    created_at: datetime

    @classmethod
    def from_game(cls, game: Game) -> "GameSummary":
        return cls(
            id=game.id,
            word_length=game.word_length,
            status=game.status,
            guesses_used=len(game.guesses),
            max_guesses=max_guesses(game.word_length),
            answer=game.answer if game.status != GameStatus.IN_PROGRESS else None,
            created_at=_as_utc(game.created_at),
        )


def _as_utc(value: datetime) -> datetime:
    """SQLite stores datetimes without a timezone; they are always saved as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
