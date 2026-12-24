import pytest

from documind.rag.extraction import (
    PageWarning,
    PdfPage,
    PdfReader,
    PdfReadError,
    Table,
    TextLine,
    needs_ocr,
    page_warnings,
)
from documind.rag.pdfplumber_reader import PdfplumberReader
from documind.rag.tests.pdf_factory import UNMAPPED, ImageBox, build_pdf, draw_table

FULL_PAGE = (0, 0, 595, 842)
LONG_LINE = "Knjiga se vraća u roku od 21 dan, a članarina se plaća jednom godišnje."


@pytest.fixture
def reader() -> PdfReader:
    return PdfplumberReader()


def test_reads_text_page_by_page(reader: PdfReader) -> None:
    content = build_pdf(
        [["Rok za vraćanje knjige", "je 21 dan."], ["Članarina: đačka, šest KM, važi."]]
    )

    assert [(page.number, page.text) for page in reader.read_pages(content)] == [
        (1, "Rok za vraćanje knjige\nje 21 dan."),
        (2, "Članarina: đačka, šest KM, važi."),
    ]


def test_page_without_text_keeps_its_place(reader: PdfReader) -> None:
    pages = reader.read_pages(build_pdf([["Prva"], [], ["Treća"]]))

    assert [(page.number, page.text) for page in pages] == [(1, "Prva"), (2, ""), (3, "Treća")]


@pytest.mark.parametrize("shaded", [False, True])
def test_table_is_read_by_cells_between_the_text_around_it(reader: PdfReader, shaded: bool) -> None:
    rows = [["Vrsta", "Rok", "Napomena"], ["Knjiga", "najviše\n21 dan", ""]]
    lines = ["Rokovi", "za vraćanje", *[""] * 20, "Kraj"]
    content = build_pdf([lines], drawings={1: draw_table(rows, top=700, shaded=shaded)})

    [page] = reader.read_pages(content)

    contents = [block.text if isinstance(block, TextLine) else block for block in page.blocks]
    assert contents == [
        "Rokovi",
        "za vraćanje",
        Table((("Vrsta", "Rok", "Napomena"), ("Knjiga", "najviše\n21 dan", ""))),
        "Kraj",
    ]


def test_same_line_is_at_the_same_height_on_every_page(reader: PdfReader) -> None:
    first, second = reader.read_pages(build_pdf([["Biblioteka", "a"], ["Biblioteka", "b"]]))

    assert first.blocks[0] == second.blocks[0]
    assert first.blocks[0].top < first.blocks[1].top


def test_text_in_tables_counts_when_deciding_on_ocr(reader: PdfReader) -> None:
    rows = [["Vrsta građe", "Rok za vraćanje"], ["Knjiga iz čitaonice", "Istog radnog dana"]]

    [page] = reader.read_pages(build_pdf([[]], drawings={1: draw_table(rows, top=700)}))

    assert not needs_ocr(page)


@pytest.mark.parametrize(
    "content",
    [b"", b"not a pdf", build_pdf([["Tekst"]])[:200], build_pdf([])],
    ids=["empty", "other format", "truncated", "no pages"],
)
def test_unreadable_file_is_an_error_not_an_empty_result(reader: PdfReader, content: bytes) -> None:
    with pytest.raises(PdfReadError):
        reader.read_pages(content)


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
    page = PdfPage(
        number=1, blocks=(TextLine(text, top=60),), image_share=0, broken_character_share=0
    )

    assert needs_ocr(page) is expected


@pytest.mark.parametrize(
    ("line", "images", "expected"),
    [
        (LONG_LINE, [], []),
        (LONG_LINE, [(0, 0, 595, 400)], []),
        (LONG_LINE, [FULL_PAGE], [PageWarning.LARGE_IMAGE]),
        (LONG_LINE + UNMAPPED, [], []),
        (LONG_LINE + UNMAPPED * 3, [], [PageWarning.BROKEN_CHARACTERS]),
        ("7", [FULL_PAGE], []),
    ],
    ids=["clean", "smaller image", "large image", "one bad letter", "broken font", "goes to OCR"],
)
def test_suspicious_page_gives_a_warning(
    reader: PdfReader, line: str, images: list[ImageBox], expected: list[PageWarning]
) -> None:
    [page] = reader.read_pages(build_pdf([[line]], images={1: images}))

    assert page_warnings(page) == expected
