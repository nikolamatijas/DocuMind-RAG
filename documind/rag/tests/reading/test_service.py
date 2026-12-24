import threading
from collections.abc import Iterator
from dataclasses import replace

import pytest

from documind.rag.configuration import build_document_reader
from documind.rag.reading.adapters.pdfium_renderer import PdfiumRenderer
from documind.rag.reading.interfaces import DocumentReadError, OcrError, PdfReadError
from documind.rag.reading.page import PdfPage, TextLine
from documind.rag.reading.page_checks import PageWarning
from documind.rag.reading.service import DocumentReader, SuspiciousPage
from documind.rag.tests.reading.pdf_factory import UNMAPPED, build_pdf

LONG_LINE = "Knjiga se vraća u roku od 21 dan, a članarina se plaća jednom godišnje."


class FakeRenderer:
    """The image of a page is just its number."""

    def render_pages(self, content: bytes, page_numbers: list[int], dpi: int) -> Iterator[bytes]:
        yield from (str(number).encode() for number in page_numbers)


class FakeOcr:
    """Reads what was prepared for a page, and fails on pages that were not prepared."""

    def __init__(self, texts: dict[int, str]) -> None:
        self.texts = texts

    def read_lines(self, image: bytes, dpi: int) -> list[TextLine]:
        number = int(image)
        if number not in self.texts:
            raise OcrError("Tesseract failed with exit code 1.")
        return [TextLine(self.texts[number], top=60)] if self.texts[number] else []


def make_reader(texts: dict[int, str], parallel_pages: int = 1) -> DocumentReader:
    return replace(
        build_document_reader(),
        page_renderer=FakeRenderer(),
        ocr_engine=FakeOcr(texts),
        ocr_parallel_pages=parallel_pages,
    )


def texts_of(pages: list[PdfPage]) -> list[tuple[int, str]]:
    return [(page.number, page.text) for page in pages]


@pytest.mark.parametrize("parallel_pages", [1, 2, 8])
def test_only_pages_without_text_are_read_with_ocr_and_order_is_kept(parallel_pages: int) -> None:
    content = build_pdf([[LONG_LINE], [], ["3"], [LONG_LINE + " Kraj."], []])
    reader = make_reader({2: "Prvi sken", 3: "Drugi sken", 5: "Treći sken"}, parallel_pages)

    result = reader.read(content)

    assert texts_of(result.pages) == [
        (1, LONG_LINE),
        (2, "Prvi sken"),
        (3, "Drugi sken"),
        (4, LONG_LINE + " Kraj."),
        (5, "Treći sken"),
    ]
    assert result.suspicious_pages == []


def test_failed_page_fails_the_document_and_is_named() -> None:
    reader = make_reader({1: "Prvi sken", 3: "Treći sken"}, parallel_pages=3)

    with pytest.raises(DocumentReadError, match=r"^Page 2: ") as caught:
        reader.read(build_pdf([[], [], []]))

    assert caught.value.page_number == 2


def test_suspicious_pages_are_loaded_and_reported() -> None:
    content = build_pdf([[], ["7"], [LONG_LINE + UNMAPPED * 5]])

    result = make_reader({1: "", 2: ""}).read(content)

    assert [page.number for page in result.pages] == [1, 2, 3]
    assert result.pages[1].text == "7"
    assert result.suspicious_pages == [
        SuspiciousPage(1, PageWarning.OCR_FOUND_NOTHING),
        SuspiciousPage(2, PageWarning.OCR_FOUND_NOTHING),
        SuspiciousPage(3, PageWarning.BROKEN_CHARACTERS),
    ]


def test_configured_number_of_pages_is_read_at_once() -> None:
    meeting = threading.Barrier(3, timeout=10)

    class WaitingOcr:
        def read_lines(self, image: bytes, dpi: int) -> list[TextLine]:
            # Passes only when three pages are here at the same time.
            meeting.wait()
            return [TextLine(f"Sken {int(image)}", top=60 + int(image) * 20)]

    reader = replace(make_reader({}, parallel_pages=3), ocr_engine=WaitingOcr())

    assert len(reader.read(build_pdf([[]] * 6)).pages) == 6


def test_real_tools_read_a_page_with_little_text() -> None:
    result = build_document_reader().read(build_pdf([[LONG_LINE], ["Rok je 21 dan."]]))

    assert result.pages[1].text == "Rok je 21 dan."


def test_unreadable_page_image_is_named() -> None:
    with pytest.raises(PdfReadError):
        list(PdfiumRenderer().render_pages(b"not a pdf", [1], dpi=300))
