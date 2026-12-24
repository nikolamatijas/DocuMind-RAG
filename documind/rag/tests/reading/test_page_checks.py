import pytest

from documind.rag.reading.adapters.pdfplumber_reader import PdfplumberReader
from documind.rag.reading.interfaces import PdfReader
from documind.rag.reading.page import PdfPage, TextLine
from documind.rag.reading.page_checks import PageWarning, needs_ocr, page_warnings
from documind.rag.tests.reading.pdf_factory import UNMAPPED, build_pdf, draw_table

LONG_LINE = "Knjiga se vraća u roku od 21 dan, a članarina se plaća jednom godišnje."


@pytest.fixture
def reader() -> PdfReader:
    return PdfplumberReader()


def test_text_in_tables_counts_when_deciding_on_ocr(reader: PdfReader) -> None:
    rows = [["Vrsta građe", "Rok za vraćanje"], ["Knjiga iz čitaonice", "Istog radnog dana"]]

    [page] = reader.read_pages(build_pdf([[]], drawings={1: draw_table(rows, top=700)}))

    assert not needs_ocr(page)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", True),
        ("7", True),
        ("a" * 49, True),
        ("a" * 50, False),
        ("a" * 49 + " \n\t" * 20, True),
    ],
    ids=["scan", "scan with page number", "below", "at threshold", "whitespace ignored"],
)
def test_page_with_little_text_needs_ocr(text: str, expected: bool) -> None:
    page = PdfPage(number=1, blocks=(TextLine(text, top=60),), broken_character_share=0)

    assert needs_ocr(page) is expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (LONG_LINE, []),
        (LONG_LINE + UNMAPPED, []),
        (LONG_LINE + UNMAPPED * 3, [PageWarning.BROKEN_CHARACTERS]),
        (UNMAPPED, []),
    ],
    ids=["clean", "one bad letter", "broken font", "goes to OCR"],
)
def test_suspicious_page_gives_a_warning(
    reader: PdfReader, line: str, expected: list[PageWarning]
) -> None:
    [page] = reader.read_pages(build_pdf([[line]]))

    assert page_warnings(page) == expected
