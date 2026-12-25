"""Tools that can be replaced. Libraries and their errors stay behind these."""

from typing import Protocol

from documind.rag.reading.page import Page


class DocumentParser(Protocol):
    """Turns a document into pages of text and tables, with OCR where it is needed."""

    def parse(self, content: bytes) -> list[Page]:
        """Return every page, also the empty ones. Raise DocumentReadError if any fails."""
        ...
