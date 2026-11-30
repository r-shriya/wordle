import pytest

from game_logic import LetterStatus, score_guess

C = LetterStatus.CORRECT
P = LetterStatus.PRESENT
A = LetterStatus.ABSENT


@pytest.mark.parametrize(
    "guess, answer, expected",
    [
        # Basic cases
        ("CRANE", "CRANE", [C, C, C, C, C]),  # exact match
        ("MOIST", "CRANE", [A, A, A, A, A]),  # no shared letters
        ("NACRE", "CRANE", [P, P, P, P, C]),  # all letters right, mostly wrong spots
        # Duplicate letters (rule 5)
        # Guess has two B's, answer has two B's: one green, one yellow
        ("BABES", "ABBEY", [P, P, C, C, A]),
        # Guess has three E's, answer has two: only two get colored, the third is gray
        ("EERIE", "SPEED", [P, P, A, A, A]),
        # The green E uses up the only E, so the earlier E's must be gray, not yellow
        ("EERIE", "ABIDE", [A, A, A, P, C]),
        # Mix of green and yellow across repeated L's and A's
        ("ALLAY", "LLAMA", [P, C, P, P, A]),
        # Longer word lengths (game supports 5-8)
        ("TRIANGLE", "TERMINAL", [C, P, P, P, P, A, P, P]),
        ("ABSOLUTE", "ABSOLUTE", [C] * 8),
        # 8 letters with duplicates: double L both green; two O's -> one green, one yellow
        ("BALLOONS", "BALLROOM", [C, C, C, C, P, C, A, A]),
        # 8 letters, guess has four O's but answer has three: all three are used by
        # greens, so the extra O is gray. The second K is gray because the only K is green.
        ("COOKBOOK", "BOOKSHOP", [A, C, C, C, P, A, C, A]),
    ],
)
def test_score_guess(guess, answer, expected):
    assert score_guess(guess, answer) == expected


def test_score_guess_is_case_insensitive():
    assert score_guess("crane", "CRANE") == [C] * 5


def test_score_guess_rejects_length_mismatch():
    with pytest.raises(ValueError):
        score_guess("CRANES", "CRANE")
