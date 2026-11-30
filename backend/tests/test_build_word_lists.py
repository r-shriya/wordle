import pytest

from scripts.build_word_lists import is_likely_plural, parse_words

DICTIONARY = {"CRANE", "BOX", "BERRY", "KNIFE", "WOLF", "GLASS", "BONUS", "FOCUS"}


@pytest.mark.parametrize(
    "word",
    [
        "CRANES",  # +S
        "BOXES",  # +ES
        "BERRIES",  # Y -> IES
        "KNIVES",  # FE -> VES
        "WOLVES",  # F -> VES
    ],
)
def test_plurals_are_detected(word):
    assert is_likely_plural(word, DICTIONARY)


@pytest.mark.parametrize(
    "word",
    [
        "GLASS",  # ends in SS
        "BONUS",  # 'BONU' is not a word
        "FOCUS",  # 'FOCU' is not a word
        "CRANE",  # doesn't end in S
    ],
)
def test_singular_words_are_not_plurals(word):
    assert not is_likely_plural(word, DICTIONARY)


def test_parse_words_ignores_comments_and_blank_lines():
    text = "# a comment\n\ncrane\nGLASS\n  wolf  \n"
    assert parse_words(text) == {"CRANE", "GLASS", "WOLF"}
