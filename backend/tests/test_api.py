"""End-to-end tests of the HTTP API."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from models import Game


@pytest.fixture
def game_id(session):
    """A game whose answer we know (CRANE), created directly in the test database."""
    game = Game(answer="CRANE", word_length=5)
    session.add(game)
    session.commit()
    return str(game.id)


def guess(client, game_id, word):
    return client.post(f"/games/{game_id}/guesses", json={"guess": word})


# --- POST /games ---


def test_create_game_defaults_to_five_letters(client):
    response = client.post("/games")
    assert response.status_code == 201
    body = response.json()
    assert body["word_length"] == 5
    assert body["max_guesses"] == 6
    assert body["guesses_remaining"] == 6
    assert body["status"] == "in_progress"
    assert body["guesses"] == []
    assert body["answer"] is None
    uuid.UUID(body["id"])  # raises if not a valid UUID


@pytest.mark.parametrize("length", [5, 6, 7, 8])
def test_create_game_with_each_supported_length(client, length):
    body = client.post("/games", json={"word_length": length}).json()
    assert body["word_length"] == length
    assert body["max_guesses"] == length + 1


@pytest.mark.parametrize("length", [4, 9, "five"])
def test_create_game_rejects_bad_length_with_readable_message(client, length):
    response = client.post("/games", json={"word_length": length})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, str)
    assert "word_length" in detail


# --- GET /games/{id} ---


def test_get_game(client, game_id):
    response = client.get(f"/games/{game_id}")
    assert response.status_code == 200
    assert response.json()["id"] == game_id


def test_get_unknown_game_is_404(client):
    response = client.get(f"/games/{uuid.uuid4()}")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_get_game_with_malformed_id_is_404(client):
    # A URL like /games/abc points at a game that doesn't exist, same as an unknown UUID
    response = client.get("/games/not-a-uuid")
    assert response.status_code == 404
    assert response.json()["detail"] == "Game not-a-uuid not found"


def test_guess_on_malformed_id_is_404(client):
    assert guess(client, "not-a-uuid", "CRANE").status_code == 404


# --- POST /games/{id}/guesses ---


def test_guess_returns_full_state_with_feedback(client, game_id):
    response = guess(client, game_id, "nacre")
    assert response.status_code == 200
    body = response.json()
    assert body["guesses_remaining"] == 5
    assert body["guesses"][0]["word"] == "NACRE"
    assert [f["status"] for f in body["guesses"][0]["feedback"]] == [
        "present",
        "present",
        "present",
        "present",
        "correct",
    ]


def test_answer_never_appears_while_in_progress(client, game_id):
    response = guess(client, game_id, "SLATE")
    assert "CRANE" not in response.text
    assert "CRANE" not in client.get(f"/games/{game_id}").text


def test_winning_reveals_answer(client, game_id):
    body = guess(client, game_id, "CRANE").json()
    assert body["status"] == "won"
    assert body["answer"] == "CRANE"


def test_losing_reveals_answer(client, game_id):
    for _ in range(6):
        body = guess(client, game_id, "MOIST").json()
    assert body["status"] == "lost"
    assert body["answer"] == "CRANE"
    assert body["guesses_remaining"] == 0


def test_guess_after_game_over_is_409(client, game_id):
    guess(client, game_id, "CRANE")
    response = guess(client, game_id, "SLATE")
    assert response.status_code == 409
    assert "won" in response.json()["detail"]


@pytest.mark.parametrize(
    "word, message",
    [("ABCDE", "Not in word list"), ("CRANES", "5 letters"), ("CR4NE", "letters")],
)
def test_invalid_guess_is_422_and_does_not_use_a_turn(client, game_id, word, message):
    response = guess(client, game_id, word)
    assert response.status_code == 422
    assert message in response.json()["detail"]
    assert client.get(f"/games/{game_id}").json()["guesses_remaining"] == 6


def test_guess_missing_field_is_422_with_readable_message(client, game_id):
    response = client.post(f"/games/{game_id}/guesses", json={})
    assert response.status_code == 422
    assert "guess" in response.json()["detail"]


def test_guess_on_unknown_game_is_404(client):
    assert guess(client, uuid.uuid4(), "CRANE").status_code == 404


# --- GET /games ---


def test_list_games_returns_summaries_newest_first(client, session):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    old = Game(answer="CRANE", word_length=5, created_at=start)
    new = Game(answer="MARKET", word_length=6, created_at=start + timedelta(hours=1))
    session.add_all([old, new])
    session.commit()
    guess(client, old.id, "CRANE")  # finish the older game

    games = client.get("/games").json()

    assert [g["id"] for g in games] == [str(new.id), str(old.id)]
    assert games[0] == {
        "id": str(new.id),
        "word_length": 6,
        "status": "in_progress",
        "guesses_used": 0,
        "max_guesses": 7,
        "answer": None,
        "created_at": "2026-01-01T01:00:00Z",
    }
    assert games[1]["status"] == "won"
    assert games[1]["guesses_used"] == 1
    assert games[1]["answer"] == "CRANE"


def test_list_games_empty(client):
    assert client.get("/games").json() == []
