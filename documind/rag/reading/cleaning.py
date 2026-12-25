"""Removes page content that would only add noise to search."""

import re
from collections import defaultdict
from dataclasses import dataclass, replace

from documind.rag.reading.page import PdfPage, Table, TextLine

REPEATED_LINE_PAGE_SHARE = 0.5
# With fewer pages, half of them is one page, and every line would count as repeated.
REPEATED_LINE_MIN_PAGES = 3
# In points. The same footer can sit a fraction of a point higher on some pages.
_SAME_HEIGHT_TOLERANCE = 2

CONTENTS_LINE_SHARE = 0.5
# Below this, a title page whose only line is repeated later would count as contents.
CONTENTS_MIN_LINES = 5
# In characters. Ordinary sentences too often start with a line shorter than this.
CONTENTS_MIN_HEADING_LENGTH = 8


@dataclass(frozen=True)
class _LinePosition:
    page_number: int
    top: float


def remove_repeated_lines(pages: list[PdfPage]) -> list[PdfPage]:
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


def remove_contents_pages(pages: list[PdfPage]) -> list[PdfPage]:
    """Drop tables of contents: pages where enough lines are headings of later pages.

    A line counts even if it only starts with a heading, because OCR can read the dots
    after it as letters.

    Such a page names every topic and answers nothing. The other pages keep their
    numbers. Remove repeated lines first, or headers and footers count as headings.
    """
    kept = []
    later_lines: set[str] = set()
    for page in reversed(pages):
        lines = _comparable_lines(page)
        if not _is_contents_page(lines, later_lines):
            kept.append(page)
        later_lines.update(lines)
    kept.reverse()
    return kept


def _positions_by_text(pages: list[PdfPage]) -> dict[str, list[_LinePosition]]:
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


def _is_contents_page(lines: list[str], later_lines: set[str]) -> bool:
    if len(lines) < CONTENTS_MIN_LINES:
        return False
    headings = tuple(line for line in later_lines if len(line) >= CONTENTS_MIN_HEADING_LENGTH)
    found_later = sum(line in later_lines or line.startswith(headings) for line in lines)
    return found_later / len(lines) >= CONTENTS_LINE_SHARE


def _comparable_lines(page: PdfPage) -> list[str]:
    """Return lines of text in the form that is the same in the contents and in a heading."""
    lines = [_heading_only(block.text) for block in page.blocks if isinstance(block, TextLine)]
    return [line for line in lines if line]


def _heading_only(text: str) -> str:
    """Turn "1.2 Uvod ..... 7" into "uvod"."""
    without_page_number = re.sub(r"[\s.…]*\d*$", "", text.strip())
    without_numbering = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", without_page_number)
    return without_numbering.casefold()


def _without_digits(text: str) -> str:
    return re.sub(r"\d+", "#", text)
