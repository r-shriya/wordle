"""Generate the word lists used by the game.

Run from the backend/ directory (needs requirements-dev.txt installed):

    python scripts/build_word_lists.py                 # downloads ENABLE
    python scripts/build_word_lists.py enable1.txt     # or use a local copy

Writes, for each word length 5-8:
    words/allowed_<n>.txt  - every ENABLE word of that length (valid guesses)
    words/answers_<n>.txt  - common, non-plural, non-excluded words (possible answers)

The output files are committed, so the app itself never needs this script,
wordfreq, or network access.
"""

import sys
import urllib.request
from pathlib import Path

ENABLE_URL = "https://raw.githubusercontent.com/dolph/dictionary/master/enable1.txt"
WORD_LENGTHS = range(5, 9)
# Zipf frequency: log10 of occurrences per billion words. 3.5 = roughly
# 3 per million words, i.e. words most adult English speakers know.
MIN_ZIPF_FREQUENCY = 3.5

BACKEND_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BACKEND_DIR / "words"
EXCLUSIONS_PATH = Path(__file__).resolve().parent / "answer_exclusions.txt"


def parse_words(text: str) -> set[str]:
    """Uppercase every purely alphabetic line."""
    return {line.strip().upper() for line in text.splitlines() if line.strip().isalpha()}


def load_source(path: str | None) -> set[str]:
    if path:
        return parse_words(Path(path).read_text())
    with urllib.request.urlopen(ENABLE_URL) as response:
        return parse_words(response.read().decode("utf-8"))


def is_likely_plural(word: str, dictionary: set[str]) -> bool:
    """True if `word` looks like a plural of another dictionary word.

    CRANES -> CRANE, BOXES -> BOX, BERRIES -> BERRY, KNIVES -> KNIFE and
    WOLVES -> WOLF are plural. GLASS (ends in SS) and BONUS ('BONU' is not
    a word) are not.
    """
    if not word.endswith("S") or word.endswith("SS"):
        return False
    stem_ves = word[:-3]  # KNIVES -> KNI, WOLVES -> WOL
    return (
        word[:-1] in dictionary
        or (word.endswith("ES") and word[:-2] in dictionary)
        or (word.endswith("IES") and word[:-3] + "Y" in dictionary)
        or (
            word.endswith("VES")
            and (stem_ves + "F" in dictionary or stem_ves + "FE" in dictionary)
        )
    )


def build_lists(
    dictionary: set[str], exclusions: set[str]
) -> dict[int, tuple[list[str], list[str]]]:
    """Return {length: (allowed_words, answer_words)}, both sorted."""
    from wordfreq import zipf_frequency  # dev-only dependency

    lists = {}
    for length in WORD_LENGTHS:
        allowed = sorted(w for w in dictionary if len(w) == length)
        answers = [
            w
            for w in allowed
            if w not in exclusions
            and not is_likely_plural(w, dictionary)
            and zipf_frequency(w.lower(), "en") >= MIN_ZIPF_FREQUENCY
        ]
        lists[length] = (allowed, answers)
    return lists


def main() -> None:
    dictionary = load_source(sys.argv[1] if len(sys.argv) > 1 else None)
    exclusions = parse_words(EXCLUSIONS_PATH.read_text())
    OUTPUT_DIR.mkdir(exist_ok=True)

    for length, (allowed, answers) in build_lists(dictionary, exclusions).items():
        (OUTPUT_DIR / f"allowed_{length}.txt").write_text("\n".join(allowed) + "\n")
        (OUTPUT_DIR / f"answers_{length}.txt").write_text("\n".join(answers) + "\n")
        print(f"{length} letters: {len(allowed):>6} allowed, {len(answers):>5} answers")


if __name__ == "__main__":
    main()
