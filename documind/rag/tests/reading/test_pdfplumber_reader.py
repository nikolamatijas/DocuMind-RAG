import pytest

from documind.rag.reading.adapters.pdfplumber_reader import PdfplumberReader
from documind.rag.reading.interfaces import PdfReader, PdfReadError
from documind.rag.reading.page import Table, TextLine
from documind.rag.tests.reading.pdf_factory import build_pdf, draw_table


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


@pytest.mark.parametrize(
    "content",
    [b"", b"not a pdf", build_pdf([["Tekst"]])[:200], build_pdf([])],
    ids=["empty", "other format", "truncated", "no pages"],
)
def test_unreadable_file_is_an_error_not_an_empty_result(reader: PdfReader, content: bytes) -> None:
    with pytest.raises(PdfReadError):
        reader.read_pages(content)
