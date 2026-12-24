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
        embedded = self.pdf_reader.read_pages(content)
        ocr_lines = self._read_scans(content, [page.number for page in embedded if needs_ocr(page)])

        pages: list[PdfPage] = []
        suspicious: list[SuspiciousPage] = []
        for page in embedded:
            warnings = page_warnings(page)
            lines = ocr_lines.get(page.number)
            if lines:
                page = replace(page, blocks=tuple(lines), broken_character_share=0.0)
            elif lines is not None:
                warnings = [PageWarning.OCR_FOUND_NOTHING]
            pages.append(page)
            suspicious += [SuspiciousPage(page.number, warning) for warning in warnings]

        return DocumentContent(
            pages=remove_contents_pages(remove_repeated_lines(pages)),
            suspicious_pages=suspicious,
        )

    def _read_scans(self, content: bytes, page_numbers: list[int]) -> dict[int, list[TextLine]]:
        """Return the lines of each page. Only as many images as are read at once are kept."""
        if not page_numbers:
            return {}
        images = self.page_renderer.render_pages(content, page_numbers, self.ocr_dpi)
        lines: dict[int, list[TextLine]] = {}
        with ThreadPoolExecutor(self.ocr_parallel_pages) as pool:
            for group in batched(
                zip(page_numbers, images, strict=True), self.ocr_parallel_pages, strict=False
            ):
                numbers, group_images = zip(*group, strict=True)
                lines.update(
                    zip(numbers, pool.map(self._read_scan, numbers, group_images), strict=True)
                )
        return lines

    def _read_scan(self, page_number: int, image: bytes) -> list[TextLine]:
        try:
            return self.ocr_engine.read_lines(image, self.ocr_dpi)
        except OcrError as error:
            raise DocumentReadError(str(error), page_number) from error
