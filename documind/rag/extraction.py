"""What the rest of the code knows about reading PDFs, whichever library does it."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

# Pages with fewer embedded characters go to OCR. Above zero, so that a scan with
# a digitally added page number is not mistaken for a page that has its text.
OCR_MIN_CHARACTERS = 50

# Pages that keep their embedded text but may have a broken font.
WARN_BROKEN_CHARACTER_SHARE = 0.03


@dataclass(frozen=True)
class TextLine:
    """One line of running text. The top is its distance from the page top, in points."""

    text: str
    top: float


@dataclass(frozen=True)
class Table:
    """Cells by row, header included. Line breaks inside a cell are kept."""

    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class PdfPage:
    """Content embedded in one page, with a signal that tells how far to trust it.

    Blocks go from top to bottom.

    The number is the physical page, counted from 1. The share goes from 0 to 1.
    """

    number: int
    blocks: tuple[TextLine | Table, ...]
    broken_character_share: float

    @property
    def text(self) -> str:
        """Everything on the page as plain text, one table cell after another."""
        parts: list[str] = []
        for block in self.blocks:
            if isinstance(block, Table):
                parts.extend(cell for row in block.rows for cell in row)
            else:
                parts.append(block.text)
        return "\n".join(parts)


class PageWarning(StrEnum):
    """Why someone should look at a page whose embedded text was used."""

    BROKEN_CHARACTERS = "broken_characters"


class PdfReadError(Exception):
    """The file cannot be read as a PDF: damaged, password protected or without pages."""


class PdfReader(Protocol):
    """Reads embedded text. Pages without any are returned too, with empty text."""

    def read_pages(self, content: bytes) -> list[PdfPage]: ...


def needs_ocr(page: PdfPage, min_characters: int = OCR_MIN_CHARACTERS) -> bool:
    """Tell whether the page has too little embedded text, not counting whitespace."""
    return sum(not character.isspace() for character in page.text) < min_characters


def page_warnings(page: PdfPage) -> list[PageWarning]:
    """Return what looks suspicious. A page that goes to OCR is not judged by its text."""
    if needs_ocr(page):
        return []
    warnings = []
    if page.broken_character_share >= WARN_BROKEN_CHARACTER_SHARE:
        warnings.append(PageWarning.BROKEN_CHARACTERS)
    return warnings
