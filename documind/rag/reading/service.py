"""Reads a whole document and removes what would only add noise to search."""

from dataclasses import dataclass

from documind.rag.reading.interfaces import DocumentParser
from documind.rag.reading.page import Page
from documind.rag.reading.postprocessing.contents_pages import remove_contents_pages
from documind.rag.reading.postprocessing.page_warnings import PageWarning, page_warnings
from documind.rag.reading.postprocessing.repeated_lines import remove_repeated_lines


@dataclass(frozen=True)
class SuspiciousPage:
    """A page that was read, but that someone should look at."""

    page_number: int
    warning: PageWarning


@dataclass(frozen=True)
class DocumentContent:
    """Cleaned pages in order. Contents pages are missing, the others keep their numbers."""

    pages: list[Page]
    suspicious_pages: list[SuspiciousPage]


@dataclass(frozen=True)
class DocumentReader:
    """Reads documents with the given tool."""

    parser: DocumentParser

    def read(self, content: bytes) -> DocumentContent:
        """Raise DocumentReadError if any page fails, so that no page is lost silently."""
        pages = self.parser.parse(content)
        return DocumentContent(
            pages=remove_contents_pages(remove_repeated_lines(pages)),
            suspicious_pages=[
                SuspiciousPage(page.number, warning)
                for page in pages
                for warning in page_warnings(page)
            ],
        )
