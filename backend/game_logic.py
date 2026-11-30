"""Pure Wordle game rules. No web framework or database code lives here."""

from collections import Counter
from enum import Enum

# Players can choose any word length in this range (inclusive).
MIN_WORD_LENGTH = 5
MAX_WORD_LENGTH = 8


class LetterStatus(str, Enum):
    CORRECT = "correct"  # right letter, right spot (green)
    PRESENT = "present"  # letter is in the answer, but in a different spot (yellow)
    ABSENT = "absent"  # letter is not in the answer, or all its copies are used up (gray)


class GameStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    WON = "won"
    LOST = "lost"


def max_guesses(word_length: int) -> int:
    """Players always get one more guess than the number of letters."""
    return word_length + 1


def game_status(guesses: list[str], answer: str) -> GameStatus:
    """Decide the game's status from the guesses made so far."""
    if guesses and guesses[-1].upper() == answer.upper():
        return GameStatus.WON
    if len(guesses) >= max_guesses(len(answer)):
        return GameStatus.LOST
    return GameStatus.IN_PROGRESS


def score_guess(guess: str, answer: str) -> list[LetterStatus]:
    """Return a status for each letter of `guess` compared against `answer`.

    Uses two passes so repeated letters are handled correctly: each letter in
    the answer can be matched at most once, and exact matches take priority.
    """
    guess = guess.upper()
    answer = answer.upper()
    if len(guess) != len(answer):
        raise ValueError(
            f"Guess length {len(guess)} does not match answer length {len(answer)}"
        )

    result = [LetterStatus.ABSENT] * len(guess)
    # Letters in the answer that have not been matched by a green yet
    unmatched = Counter()

    # Pass 1: exact matches. They claim their letter first.
    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            result[i] = LetterStatus.CORRECT
        else:
            unmatched[a] += 1

    # Pass 2: wrong-spot matches, left to right, while unused copies remain.
    for i, g in enumerate(guess):
        if result[i] is LetterStatus.CORRECT:
            continue
        if unmatched[g] > 0:
            result[i] = LetterStatus.PRESENT
            unmatched[g] -= 1

    return result
