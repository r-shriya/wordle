import random

import pytest

from game_logic import MAX_WORD_LENGTH, MIN_WORD_LENGTH
from words import answer_pool, is_valid_word, random_answer

LENGTHS = range(MIN_WORD_LENGTH, MAX_WORD_LENGTH + 1)


# --- is_valid_word (rule 6) ---


@pytest.mark.parametrize("word", ["CRANE", "crane", "CRANES", "MACHINE", "TERMINAL"])
def test_real_words_are_valid(word):
    assert is_valid_word(word)


@pytest.mark.parametrize(
    "word",
    [
        "ABCDE",  # the README's example of an invalid guess
        "QZXJK",
        "WORD",  # real word, but 4 letters is not a supported length
        "AARDVARKS",  # real word, but 9 letters
        "",
    ],
)
def test_invalid_words_are_rejected(word):
    assert not is_valid_word(word)


# --- the answer lists themselves ---


@pytest.mark.parametrize("length", LENGTHS)
def test_every_answer_is_a_valid_guess_of_the_right_length(length):
    pool = answer_pool(length)
    assert len(pool) > 1000
    for word in pool:
        assert len(word) == length
        assert is_valid_word(word)


@pytest.mark.parametrize("word", ["CRANES", "KNIVES", "PARIS", "TEXAS"])
def test_plurals_and_proper_names_are_not_answers(word):
    assert word not in answer_pool(len(word))


# --- random_answer ---


@pytest.mark.parametrize("length", LENGTHS)
def test_random_answer_comes_from_the_pool(length):
    assert random_answer(length) in answer_pool(length)


def test_random_answer_is_reproducible_with_a_seeded_rng():
    first = random_answer(5, rng=random.Random(42))
    second = random_answer(5, rng=random.Random(42))
    assert first == second


def test_random_answer_skips_excluded_words():
    pool = answer_pool(5)
    keep = pool[0]
    used = set(pool[1:])
    assert random_answer(5, exclude=used) == keep


def test_random_answer_allows_repeats_once_pool_is_exhausted():
    used = set(answer_pool(5))
    assert random_answer(5, exclude=used) in used


@pytest.mark.parametrize("length", [4, 9])
def test_random_answer_rejects_unsupported_lengths(length):
    with pytest.raises(ValueError):
        random_answer(length)
