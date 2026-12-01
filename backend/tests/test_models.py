import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from game_logic import GameStatus
from models import Game, Guess


def test_new_game_gets_defaults(session):
    game = Game(answer="CRANE", word_length=5)
    session.add(game)
    session.commit()
    session.refresh(game)

    assert isinstance(game.id, uuid.UUID)
    assert game.status == GameStatus.IN_PROGRESS
    assert game.created_at is not None
    assert game.guesses == []


def test_game_ids_are_unique(session):
    a, b = Game(answer="CRANE", word_length=5), Game(answer="MOIST", word_length=5)
    session.add_all([a, b])
    session.commit()
    assert a.id != b.id


def test_guesses_come_back_in_position_order(session):
    game = Game(answer="CRANE", word_length=5)
    session.add(game)
    session.commit()
    # Insert out of order on purpose
    session.add_all(
        [
            Guess(game_id=game.id, position=2, word="MOIST"),
            Guess(game_id=game.id, position=1, word="SLATE"),
        ]
    )
    session.commit()
    session.refresh(game)

    assert [g.word for g in game.guesses] == ["SLATE", "MOIST"]


def test_status_is_saved_and_reloaded(session):
    game = Game(answer="CRANE", word_length=5, status=GameStatus.WON)
    session.add(game)
    session.commit()
    session.expire_all()  # force a fresh read from the database

    assert session.get(Game, game.id).status == GameStatus.WON


def test_two_guesses_cannot_share_a_position(session):
    game = Game(answer="CRANE", word_length=5)
    session.add(game)
    session.commit()
    session.add_all(
        [
            Guess(game_id=game.id, position=1, word="SLATE"),
            Guess(game_id=game.id, position=1, word="MOIST"),
        ]
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_guess_must_belong_to_an_existing_game(session):
    session.add(Guess(game_id=uuid.uuid4(), position=1, word="SLATE"))
    with pytest.raises(IntegrityError):
        session.commit()
