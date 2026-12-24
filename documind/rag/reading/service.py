"""Reads a whole PDF: embedded text where there is some, OCR where there is not."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from itertools import batched

from documind.rag.reading.cleaning import remove_contents_pages, remove_repeated_lines
from documind.rag.reading.interfaces import (
    DocumentReadError,
    OcrEngine,
    OcrError,
    PageRenderer,
    PdfReader,
)
from documind.rag.reading.page import PdfPage, TextLine
from documind.rag.reading.page_checks import PageWarning, needs_ocr, page_warnings


@dataclass(frozen=True)
class SuspiciousPage:
    """A page that was read, but that someone should look at."""

    page_number: int
    warning: PageWarning


@dataclass(frozen=True)
class DocumentContent:
    """Cleaned pages in order. Contents pages are missing, the others keep their numbers."""

    pages: list[PdfPage]
    suspicious_pages: list[SuspiciousPage]


@dataclass(frozen=True)
class DocumentReader:
    """Reads documents with the given tools."""

    pdf_reader: PdfReader
    page_renderer: PageRenderer
    ocr_engine: OcrEngine
    ocr_dpi: int
    ocr_parallel_pages: int

    def read(self, content: bytes) -> DocumentContent:
        """Raise DocumentReadError if any page fails, so that no page is lost silently."""
        embedded_pages = self.pdf_reader.read_pages(content)
        scanned_page_numbers = [page.number for page in embedded_pages if needs_ocr(page)]
        ocr_lines_by_page = self._read_scans(content, scanned_page_numbers)

        pages: list[PdfPage] = []
        suspicious_pages: list[SuspiciousPage] = []
        for page in embedded_pages:
            if page.number not in ocr_lines_by_page:
                warnings = page_warnings(page)
            elif ocr_lines := ocr_lines_by_page[page.number]:
                page = replace(page, blocks=tuple(ocr_lines), broken_character_share=0.0)
                warnings = []
            else:
                warnings = [PageWarning.OCR_FOUND_NOTHING]
            pages.append(page)
            suspicious_pages += [SuspiciousPage(page.number, warning) for warning in warnings]

        return DocumentContent(
            pages=remove_contents_pages(remove_repeated_lines(pages)),
            suspicious_pages=suspicious_pages,
        )

    def _read_scans(self, content: bytes, page_numbers: list[int]) -> dict[int, list[TextLine]]:
        """Return the lines of each page, by page number."""
        if not page_numbers:
            return {}
        images = self.page_renderer.render_pages(content, page_numbers, self.ocr_dpi)
        scans = zip(page_numbers, images, strict=True)

        lines_by_page: dict[int, list[TextLine]] = {}
        with ThreadPoolExecutor(self.ocr_parallel_pages) as pool:
            # One group at a time, so that images of the other pages do not fill the memory.
            for group in batched(scans, self.ocr_parallel_pages, strict=False):
                tasks = {
                    page_number: pool.submit(self._read_scan, page_number, image)
                    for page_number, image in group
                }
                for page_number, task in tasks.items():
                    lines_by_page[page_number] = task.result()
        return lines_by_page

    def _read_scan(self, page_number: int, image: bytes) -> list[TextLine]:
        try:
            return self.ocr_engine.read_lines(image, self.ocr_dpi)
        except OcrError as error:
            raise DocumentReadError(str(error), page_number) from error
