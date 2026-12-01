"""HTTP endpoints for games. Kept thin: parse the request, call the service
layer, shape the response. Errors are turned into HTTP codes in main.py."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

import services
from db import get_session
from schemas import CreateGameRequest, GameState, GameSummary, GuessRequest

router = APIRouter(prefix="/games", tags=["games"])

SessionDep = Annotated[Session, Depends(get_session)]


def _parse_game_id(raw_id: str) -> uuid.UUID:
    """A malformed id can't match any game, so treat it as 'not found' (404),
    the same as a well-formed id that doesn't exist."""
    try:
        return uuid.UUID(raw_id)
    except ValueError:
        raise services.GameNotFoundError(f"Game {raw_id} not found") from None


@router.post("", status_code=status.HTTP_201_CREATED)
def create_game(session: SessionDep, body: CreateGameRequest | None = None) -> GameState:
    """Start a new game. Word length defaults to 5 if no body is sent."""
    body = body or CreateGameRequest()
    return GameState.from_game(services.create_game(session, body.word_length))


@router.get("")
def list_games(session: SessionDep) -> list[GameSummary]:
    """All games, newest first."""
    return [GameSummary.from_game(game) for game in services.list_games(session)]


@router.get("/{game_id}")
def get_game(game_id: str, session: SessionDep) -> GameState:
    return GameState.from_game(services.get_game(session, _parse_game_id(game_id)))


@router.post("/{game_id}/guesses")
def submit_guess(game_id: str, body: GuessRequest, session: SessionDep) -> GameState:
    """Submit a guess. Returns the full updated game state."""
    game = services.get_game(session, _parse_game_id(game_id))
    return GameState.from_game(services.submit_guess(session, game, body.guess))
