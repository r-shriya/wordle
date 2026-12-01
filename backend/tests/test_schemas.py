from datetime import timezone

from game_logic import GameStatus
from models import Game
from schemas import GameState
from services import submit_guess


def make_game(session, answer="CRANE"):
    game = Game(answer=answer, word_length=len(answer))
    session.add(game)
    session.commit()
    return game


def test_new_game_state(session):
    state = GameState.from_game(make_game(session))
    assert state.word_length == 5
    assert state.max_guesses == 6
    assert state.guesses_remaining == 6
    assert state.status == GameStatus.IN_PROGRESS
    assert state.guesses == []


def test_answer_is_hidden_while_in_progress(session):
    game = make_game(session)
    submit_guess(session, game, "SLATE")
    assert GameState.from_game(game).answer is None


def test_answer_is_revealed_after_a_win(session):
    game = make_game(session)
    submit_guess(session, game, "CRANE")
    assert GameState.from_game(game).answer == "CRANE"


def test_answer_is_revealed_after_a_loss(session):
    game = make_game(session)
    for _ in range(6):
        submit_guess(session, game, "MOIST")
    state = GameState.from_game(game)
    assert state.answer == "CRANE"
    assert state.guesses_remaining == 0


def test_guesses_include_per_letter_feedback_as_json(session):
    game = make_game(session)
    submit_guess(session, game, "NACRE")
    data = GameState.from_game(game).model_dump(mode="json")

    assert data["guesses"] == [
        {
            "word": "NACRE",
            "feedback": [
                {"letter": "N", "status": "present"},
                {"letter": "A", "status": "present"},
                {"letter": "C", "status": "present"},
                {"letter": "R", "status": "present"},
                {"letter": "E", "status": "correct"},
            ],
        }
    ]
    assert data["status"] == "in_progress"
    assert data["guesses_remaining"] == 5


def test_created_at_is_utc_after_reloading_from_database(session):
    game = make_game(session)
    session.expire_all()  # SQLite drops timezone info on save
    state = GameState.from_game(session.get(Game, game.id))
    assert state.created_at.tzinfo == timezone.utc
