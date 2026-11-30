import pytest

from game_logic import GameStatus, game_status, max_guesses


@pytest.mark.parametrize("word_length, expected", [(5, 6), (6, 7), (7, 8), (8, 9)])
def test_max_guesses_is_word_length_plus_one(word_length, expected):
    assert max_guesses(word_length) == expected


def test_no_guesses_is_in_progress():
    assert game_status([], "CRANE") == GameStatus.IN_PROGRESS


def test_wrong_guesses_below_limit_is_in_progress():
    assert game_status(["MOIST"] * 5, "CRANE") == GameStatus.IN_PROGRESS


def test_correct_guess_wins():
    assert game_status(["MOIST", "CRANE"], "CRANE") == GameStatus.WON


def test_correct_guess_is_case_insensitive():
    assert game_status(["crane"], "CRANE") == GameStatus.WON


def test_win_on_final_allowed_guess_is_won_not_lost():
    guesses = ["MOIST"] * 5 + ["CRANE"]  # 6th guess of 6
    assert game_status(guesses, "CRANE") == GameStatus.WON


def test_using_all_guesses_without_winning_is_lost():
    assert game_status(["MOIST"] * 6, "CRANE") == GameStatus.LOST


def test_seven_letter_word_allows_eight_guesses():
    assert game_status(["PICTURE"] * 7, "MACHINE") == GameStatus.IN_PROGRESS
    assert game_status(["PICTURE"] * 8, "MACHINE") == GameStatus.LOST
