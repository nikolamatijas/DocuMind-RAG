"""Removes tables of contents, which name every topic and answer nothing."""

import re

from documind.rag.reading.page import Page, TextLine

CONTENTS_LINE_SHARE = 0.5
# Below this, a title page whose only line is repeated later would count as contents.
CONTENTS_MIN_LINES = 5
# In characters. Ordinary sentences too often start with a line shorter than this.
CONTENTS_MIN_HEADING_LENGTH = 8


def remove_contents_pages(pages: list[Page]) -> list[Page]:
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


def _is_contents_page(lines: list[str], later_lines: set[str]) -> bool:
    if len(lines) < CONTENTS_MIN_LINES:
        return False
    headings = tuple(line for line in later_lines if len(line) >= CONTENTS_MIN_HEADING_LENGTH)
    found_later = sum(line in later_lines or line.startswith(headings) for line in lines)
    return found_later / len(lines) >= CONTENTS_LINE_SHARE


def _comparable_lines(page: Page) -> list[str]:
    """Return lines of text in the form that is the same in the contents and in a heading."""
    lines = [_heading_only(block.text) for block in page.blocks if isinstance(block, TextLine)]
    return [line for line in lines if line]


def _heading_only(text: str) -> str:
    """Turn "1.2 Uvod ..... 7" into "uvod"."""
    without_page_number = re.sub(r"[\s.…]*\d*$", "", text.strip())
    without_numbering = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", without_page_number)
    return without_numbering.casefold()
