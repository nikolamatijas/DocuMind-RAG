"""Removes headers and footers, which would otherwise end up in many chunks."""

import re
from collections import defaultdict
from dataclasses import dataclass, replace

from documind.rag.reading.page import Page, Table, TextLine

REPEATED_LINE_PAGE_SHARE = 0.5
# With fewer pages, half of them is one page, and every line would count as repeated.
REPEATED_LINE_MIN_PAGES = 3
# In points. The same footer can sit a fraction of a point higher on some pages.
_SAME_HEIGHT_TOLERANCE = 2


@dataclass(frozen=True)
class _LinePosition:
    page_number: int
    top: float


def remove_repeated_lines(pages: list[Page]) -> list[Page]:
    """Drop headers and footers: lines found at the same height on enough of the pages.

    Digits are ignored, so page numbers do not make a footer look different. Pages
    without text do not count, because a scan cannot show a digital footer. Decide on
    OCR before calling this, as it lowers the number of characters.
    """
    positions = _positions_by_text(pages)
    pages_with_text = sum(bool(page.blocks) for page in pages)
    needed = max(REPEATED_LINE_MIN_PAGES, pages_with_text * REPEATED_LINE_PAGE_SHARE)

    cleaned = []
    for page in pages:
        kept = tuple(
            block
            for block in page.blocks
            if isinstance(block, Table) or _count_pages_with(block, positions) < needed
        )
        cleaned.append(replace(page, blocks=kept))
    return cleaned


def _positions_by_text(pages: list[Page]) -> dict[str, list[_LinePosition]]:
    """Return where each line of text appears, with digits ignored."""
    positions: dict[str, list[_LinePosition]] = defaultdict(list)
    for page in pages:
        for block in page.blocks:
            if isinstance(block, TextLine):
                position = _LinePosition(page_number=page.number, top=block.top)
                positions[_without_digits(block.text)].append(position)
    return positions


def _count_pages_with(line: TextLine, positions: dict[str, list[_LinePosition]]) -> int:
    """Return how many pages have the same text at the same height."""
    page_numbers = {
        position.page_number
        for position in positions[_without_digits(line.text)]
        if abs(position.top - line.top) <= _SAME_HEIGHT_TOLERANCE
    }
    return len(page_numbers)


def _without_digits(text: str) -> str:
    return re.sub(r"\d+", "#", text)
