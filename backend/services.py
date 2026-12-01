"""Game operations: the layer between the API routes and the database.

Enforces the game rules and raises domain errors; the API layer decides which
HTTP status code each error becomes.
"""

import random
import uuid

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from game_logic import MAX_WORD_LENGTH, MIN_WORD_LENGTH, GameStatus, game_status
from models import Game, Guess
from words import is_valid_word, random_answer


class GameNotFoundError(Exception):
    """No game exists with the given id."""


class GameOverError(Exception):
    """The game has already been won or lost."""


class InvalidGuessError(Exception):
    """The guess is the wrong length, has non-letters, or isn't a real word."""


class InvalidWordLengthError(Exception):
    """The requested word length is outside the supported range."""


class ConcurrentGuessError(Exception):
    """Another guess for the same game was saved at the same moment."""


def create_game(session: Session, word_length: int, rng: random.Random = random) -> Game:
    """Start a new game, avoiding answers already used for this word length."""
    if not MIN_WORD_LENGTH <= word_length <= MAX_WORD_LENGTH:
        raise InvalidWordLengthError(
            f"Word length must be between {MIN_WORD_LENGTH} and {MAX_WORD_LENGTH}"
        )
    used = set(session.exec(select(Game.answer).where(Game.word_length == word_length)))
    game = Game(answer=random_answer(word_length, exclude=used, rng=rng), word_length=word_length)
    session.add(game)
    session.commit()
    session.refresh(game)
    return game


def get_game(session: Session, game_id: uuid.UUID) -> Game:
    game = session.get(Game, game_id)
    if game is None:
        raise GameNotFoundError(f"Game {game_id} not found")
    return game


def list_games(session: Session) -> list[Game]:
    """All games, newest first."""
    return list(session.exec(select(Game).order_by(Game.created_at.desc())))


def submit_guess(session: Session, game: Game, word: str) -> Game:
    """Validate and record a guess, then update the game's status.

    Invalid guesses raise before anything is saved, so they don't use a turn.
    """
    if game.status != GameStatus.IN_PROGRESS:
        raise GameOverError(f"Game is already {game.status.value}")

    word = word.strip().upper()
    if not word.isascii() or not word.isalpha():
        raise InvalidGuessError("Guess must contain only letters A-Z")
    if len(word) != game.word_length:
        raise InvalidGuessError(f"Guess must be {game.word_length} letters")
    if not is_valid_word(word):
        raise InvalidGuessError("Not in word list")

    game.guesses.append(Guess(position=len(game.guesses) + 1, word=word))
    game.status = game_status([g.word for g in game.guesses], game.answer)
    try:
        session.commit()
    except IntegrityError:
        # Another request saved a guess at this position first; the unique
        # (game_id, position) constraint rejected ours. Undo and report it.
        session.rollback()
        raise ConcurrentGuessError(
            "Another guess was submitted at the same time. Please try again."
        ) from None
    session.refresh(game)
    return game
