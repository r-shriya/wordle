import random
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from game_logic import GameStatus
from models import Game
from sqlmodel import Session

from db import create_db_and_tables, make_engine
from services import (
    ConcurrentGuessError,
    GameNotFoundError,
    GameOverError,
    InvalidGuessError,
    InvalidWordLengthError,
    create_game,
    get_game,
    list_games,
    submit_guess,
)
from words import answer_pool


def make_game(session, answer="CRANE"):
    """Create a game with a known answer, so tests can win or lose on purpose."""
    game = Game(answer=answer, word_length=len(answer))
    session.add(game)
    session.commit()
    return game


# --- create_game ---


@pytest.mark.parametrize("length", [5, 6, 7, 8])
def test_create_game_picks_an_answer_of_the_right_length(session, length):
    game = create_game(session, length)
    assert game.word_length == length
    assert game.answer in answer_pool(length)
    assert game.status == GameStatus.IN_PROGRESS
    assert get_game(session, game.id) is game  # saved to the database


def test_create_game_is_reproducible_with_a_seeded_rng(session):
    a = create_game(session, 5, rng=random.Random(7))
    session.delete(a)
    session.commit()
    b = create_game(session, 5, rng=random.Random(7))
    assert a.answer == b.answer


def test_create_game_skips_answers_already_used(session):
    pool = answer_pool(5)
    session.add_all(Game(answer=w, word_length=5) for w in pool[1:])
    session.commit()
    assert create_game(session, 5).answer == pool[0]


@pytest.mark.parametrize("length", [4, 9])
def test_create_game_rejects_unsupported_lengths(session, length):
    with pytest.raises(InvalidWordLengthError):
        create_game(session, length)


# --- get_game / list_games ---


def test_get_game_unknown_id_raises(session):
    with pytest.raises(GameNotFoundError):
        get_game(session, uuid.uuid4())


def test_list_games_newest_first(session):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i, answer in enumerate(["CRANE", "MOIST", "SLATE"]):
        session.add(Game(answer=answer, word_length=5, created_at=start + timedelta(minutes=i)))
    session.commit()
    assert [g.answer for g in list_games(session)] == ["SLATE", "MOIST", "CRANE"]


# --- submit_guess: valid guesses ---


def test_guess_is_recorded_in_order_and_uppercased(session):
    game = make_game(session)
    submit_guess(session, game, "slate")
    submit_guess(session, game, " moist ")
    assert [(g.position, g.word) for g in game.guesses] == [(1, "SLATE"), (2, "MOIST")]
    assert game.status == GameStatus.IN_PROGRESS


def test_correct_guess_wins(session):
    game = make_game(session)
    submit_guess(session, game, "SLATE")
    submit_guess(session, game, "CRANE")
    assert game.status == GameStatus.WON


def test_using_all_guesses_loses(session):
    game = make_game(session)  # 5 letters -> 6 guesses
    for _ in range(6):
        submit_guess(session, game, "MOIST")
    assert game.status == GameStatus.LOST


def test_status_change_is_saved(session):
    game = make_game(session)
    submit_guess(session, game, "CRANE")
    session.expire_all()
    assert get_game(session, game.id).status == GameStatus.WON


# --- submit_guess: rejected guesses ---


@pytest.mark.parametrize("finish_with", ["CRANE", "MOIST"])
def test_cannot_guess_after_game_is_over(session, finish_with):
    game = make_game(session)
    for _ in range(1 if finish_with == "CRANE" else 6):
        submit_guess(session, game, finish_with)
    with pytest.raises(GameOverError):
        submit_guess(session, game, "SLATE")


@pytest.mark.parametrize(
    "bad_guess, message",
    [
        ("CRANES", "5 letters"),  # wrong length
        ("CR4NE", "letters"),  # not A-Z
        ("ABCDE", "Not in word list"),  # rule 6
    ],
)
def test_invalid_guess_is_rejected_and_does_not_use_a_turn(session, bad_guess, message):
    game = make_game(session)
    with pytest.raises(InvalidGuessError, match=message):
        submit_guess(session, game, bad_guess)
    assert game.guesses == []


# --- submit_guess: two requests for the same game at the same moment ---


def test_simultaneous_guess_raises_concurrent_error_and_keeps_data_intact(tmp_path):
    # A real file database, so two sessions behave like two separate requests
    engine = make_engine(f"sqlite:///{tmp_path / 'race.db'}")
    create_db_and_tables(engine)
    with Session(engine) as setup:
        game = Game(answer="CRANE", word_length=5)
        setup.add(game)
        setup.commit()
        game_id = game.id

    with Session(engine) as first, Session(engine) as second:
        # Both requests load the game before either one saves a guess
        game_in_first = get_game(first, game_id)
        game_in_second = get_game(second, game_id)
        assert game_in_first.guesses == [] and game_in_second.guesses == []

        submit_guess(first, game_in_first, "SLATE")  # wins the race: guess #1
        with pytest.raises(ConcurrentGuessError):
            submit_guess(second, game_in_second, "MOIST")  # also tries to be guess #1

        # The losing session is still usable afterwards
        assert [g.word for g in get_game(second, game_id).guesses] == ["SLATE"]

    with Session(engine) as check:
        assert [(g.position, g.word) for g in get_game(check, game_id).guesses] == [(1, "SLATE")]
