"""Tools that can be replaced, and the errors they raise. Libraries stay behind these."""

from collections.abc import Iterator
from typing import Protocol

from documind.rag.reading.page import PdfPage, TextLine


class DocumentReadError(Exception):
    """A document cannot be read in full. The page is known when a single one is to blame."""

    def __init__(self, message: str, page_number: int | None = None) -> None:
        super().__init__(message if page_number is None else f"Page {page_number}: {message}")
        self.page_number = page_number


class PdfReadError(DocumentReadError):
    """The file cannot be read as a PDF: damaged, password protected or without pages."""


class PdfReader(Protocol):
    """Reads embedded text. Pages without any are returned too, with empty text."""

    def read_pages(self, content: bytes) -> list[PdfPage]: ...


class PageRenderer(Protocol):
    """Turns pages into images for OCR."""

    def render_pages(self, content: bytes, page_numbers: list[int], dpi: int) -> Iterator[bytes]:
        """Yield one image per page number, one at a time, because images are large."""
        ...


class OcrError(Exception):
    """The image could not be read. Not raised for a page that simply has no text."""


class OcrEngine(Protocol):
    """Reads text from the image of one page, whichever way the page is turned."""

    def read_lines(self, image: bytes, dpi: int) -> list[TextLine]:
        """Return the lines in reading order, or none when the page has no text."""
        ...
