"""Removes page content that would only add noise to search."""

import re
from collections import defaultdict
from dataclasses import replace

from documind.rag.extraction import PdfPage, TextLine

CONTENTS_HEADING = "sadržaj"

REPEATED_LINE_PAGE_SHARE = 0.5
# With fewer pages, half of them is one page, and every line would count as repeated.
REPEATED_LINE_MIN_PAGES = 3
# In points. The same footer can sit a fraction of a point higher on some pages.
_SAME_HEIGHT_TOLERANCE = 2


def remove_repeated_lines(pages: list[PdfPage]) -> list[PdfPage]:
    """Drop headers and footers: lines found at the same height on enough of the pages.

    Digits are ignored, so page numbers do not make a footer look different. Pages
    without text do not count, because a scan cannot show a digital footer. Decide on
    OCR before calling this, as it lowers the number of characters.
    """
    seen: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for page in pages:
        for block in page.blocks:
            if isinstance(block, TextLine):
                seen[_without_digits(block.text)].append((page.number, block.top))

    pages_with_text = sum(bool(page.blocks) for page in pages)
    needed = max(REPEATED_LINE_MIN_PAGES, pages_with_text * REPEATED_LINE_PAGE_SHARE)

    def is_repeated(line: TextLine) -> bool:
        found_on = {
            number
            for number, top in seen[_without_digits(line.text)]
            if abs(top - line.top) <= _SAME_HEIGHT_TOLERANCE
        }
        return len(found_on) >= needed

    return [
        replace(
            page,
            blocks=tuple(
                block
                for block in page.blocks
                if not (isinstance(block, TextLine) and is_repeated(block))
            ),
        )
        for page in pages
    ]


def remove_contents_pages(pages: list[PdfPage]) -> list[PdfPage]:
    """Drop pages that open with the contents heading. The others keep their numbers.

    Such a page names every topic and answers nothing. Remove repeated lines first, or
    a header above the heading hides it.
    """
    return [page for page in pages if not _is_contents_page(page)]


def _is_contents_page(page: PdfPage) -> bool:
    first = page.blocks[0] if page.blocks else None
    return isinstance(first, TextLine) and first.text.strip().casefold() == CONTENTS_HEADING


def _without_digits(text: str) -> str:
    return re.sub(r"\d+", "#", text)
