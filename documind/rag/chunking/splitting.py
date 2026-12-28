"""Splits what is too long for one chunk, always at the widest boundary that is enough."""

import re
from collections.abc import Callable, Iterable, Sequence

from documind.rag.chunking.table_text import CELL_SEPARATOR, join_cells

# Says whether a text is within the limit of tokens.
type Fits = Callable[[str], bool]

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_WORD_END = re.compile(r"\s+")


def pack(parts: Iterable[str], separator: str, fits: Fits) -> list[str]:
    """Join neighbours for as long as they fit. Every part has to fit alone."""
    packed = []
    current = ""
    for part in parts:
        candidate = f"{current}{separator}{part}" if current else part
        if current and not fits(candidate):
            packed.append(current)
            current = part
        else:
            current = candidate
    if current:
        packed.append(current)
    return packed


def split_text(
    text: str, fits: Fits, boundaries: Sequence[re.Pattern[str]] = (_SENTENCE_END, _WORD_END)
) -> list[str]:
    """Split between sentences. A sentence that is too long is split between words.

    A word that is too long, such as a line of dots from OCR, is cut anywhere.
    """
    if fits(text):
        return [text]
    if not boundaries:
        return pack(text, "", fits)
    boundary, *narrower = boundaries
    parts = [part for piece in boundary.split(text) for part in split_text(piece, fits, narrower)]
    return pack(parts, " ", fits)


def split_row(cell_texts: Sequence[str], fits: Fits) -> list[str]:
    """Split a row between cells, with the first one in every part, because it names the row."""
    row = join_cells(cell_texts)
    if fits(row):
        return [row]

    name, *others = cell_texts
    # Repeating a long text would leave little room for the rest, and it is not a name anyway.
    # It is long when it does not fit twice, so when it takes more than half of a chunk.
    is_name = bool(others) and fits(join_cells([name, name]))
    if not is_name:
        parts = [part for cell in cell_texts for part in split_text(cell, fits)]
        return pack(parts, CELL_SEPARATOR, fits)

    def fits_after_name(text: str) -> bool:
        return fits(join_cells([name, text]))

    parts = [part for cell in others for part in split_text(cell, fits_after_name)]
    packed = pack(parts, CELL_SEPARATOR, fits_after_name)
    return [join_cells([name, part]) for part in packed]
