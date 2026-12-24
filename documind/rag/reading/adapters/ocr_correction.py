"""Repairs the letter that Tesseract most often gets wrong in Serbian Latin text."""

import re
from dataclasses import dataclass

# Tesseract often returns this Turkish letter for a plain "i". Serbian does not use it.
_DOTLESS_I = "ı"
_SERBIAN_LETTERS = frozenset("abcčćdđefghijklmnoprsštuvzž")


@dataclass(frozen=True)
class CorrectedLine:
    """A line after correction, with the number of letters repaired and left alone."""

    text: str
    corrected_count: int
    uncertain_count: int


def correct_dotless_i(line: str) -> CorrectedLine:
    """Replace "ı" where the rest of the word shows that it was an "i".

    Only for text from OCR. Doubtful cases stay as they are: next to a digit it may be
    a 1, and among other foreign letters it may belong to a name.
    """
    has_other_words = any(
        len(word) > 1 and word.isalpha() and _DOTLESS_I not in word
        for word in re.findall(r"\w+", line)
    )
    # Split on spaces first, so that "1.ı" is seen as one item with a digit in it.
    text = re.sub(r"\S+", lambda match: _correct_item(match.group(), has_other_words), line)
    uncertain_count = text.count(_DOTLESS_I)
    return CorrectedLine(
        text=text,
        corrected_count=line.count(_DOTLESS_I) - uncertain_count,
        uncertain_count=uncertain_count,
    )


def _correct_item(item: str, has_other_words: bool) -> str:
    if any(character.isdigit() for character in item):
        return item
    return re.sub(r"\w+", lambda match: _correct_word(match.group(), has_other_words), item)


def _correct_word(word: str, has_other_words: bool) -> str:
    if word == _DOTLESS_I:
        return "i" if has_other_words else word

    others = word.replace(_DOTLESS_I, "")
    if not others or not _SERBIAN_LETTERS.issuperset(others.lower()):
        return word
    # The first letter may be a capital, so it does not say how the word is written.
    after_first = word[1:].replace(_DOTLESS_I, "")
    if not after_first or after_first.islower():
        return word.replace(_DOTLESS_I, "i")
    if others.isupper() and len(others) > 1:
        return word.replace(_DOTLESS_I, "I")
    return word
