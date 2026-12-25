import pypdfium2
import pytest
from PIL import Image

from documind.rag.reading.adapters.table_finder import FoundTable, find_tables
from documind.rag.tests.reading.pdf_factory import build_pdf, draw_table

DPI = 300
ROWS = [["Vrsta", "Rok", "Broj"], ["Knjiga", "21 dan", "1"], ["Film", "7 dana", "2"]]


def make_page(drawing: bytes = b"", lines: list[str] | None = None, dpi: int = DPI) -> Image.Image:
    page = pypdfium2.PdfDocument(build_pdf([lines or []], drawings={1: drawing}))[0]
    return page.render(scale=dpi / 72, grayscale=True).to_pil()


def edges_in_points(table: FoundTable, dpi: int = DPI) -> list[list[tuple[float, float] | None]]:
    """Return the left and top edge of every cell."""
    return [
        [cell and (cell.left * 72 / dpi, cell.top * 72 / dpi) for cell in row] for row in table.rows
    ]


@pytest.mark.parametrize("dpi", [200, 300])
@pytest.mark.parametrize("shaded", [False, True])
def test_every_cell_is_found_in_its_row_and_column(shaded: bool, dpi: int) -> None:
    page = make_page(draw_table(ROWS, top=700, shaded=shaded), ["Rokovi za povrat"], dpi)

    [table] = find_tables(page, dpi)

    # The table starts 142 points below the top edge of the page.
    expected = [[(72 + 150 * column, 142 + 40 * row) for column in range(3)] for row in range(3)]
    for found_row, expected_row in zip(edges_in_points(table, dpi), expected, strict=True):
        for found, wanted in zip(found_row, expected_row, strict=True):
            assert found == pytest.approx(wanted, abs=2)


@pytest.mark.parametrize(
    "rows",
    [[["Knjiga", "21 dan", "1"]], [["", "Rok", ""], ["", "21 dan", ""]]],
    ids=["single row", "empty columns"],
)
def test_no_row_or_column_is_skipped(rows: list[list[str]]) -> None:
    [table] = find_tables(make_page(draw_table(rows, top=700)), DPI)

    assert [[cell is not None for cell in row] for row in table.rows] == [
        [True] * len(row) for row in rows
    ]


def test_merged_cell_stands_in_its_first_column() -> None:
    merged_row = (
        b" 72 660 450 40 re S 222 620 m 222 660 l S 372 620 m 372 660 l S 72 620 450 40 re S"
    )

    [table] = find_tables(make_page(merged_row), DPI)

    assert [[cell is not None for cell in row] for row in table.rows] == [
        [True, False, False],
        [True, True, True],
    ]


def test_tables_go_from_top_to_bottom() -> None:
    drawing = draw_table(ROWS, top=400) + b" " + draw_table(ROWS[:2], top=700)

    assert [len(table.rows) for table in find_tables(make_page(drawing), DPI)] == [2, 3]


@pytest.mark.parametrize(
    "drawing",
    [
        b"",
        b"72 500 m 522 500 l S",
        draw_table([["Primljeno"], ["12"]], top=300),
        # The line between the two cells on the left stops halfway.
        b"72 500 450 200 re S 372 500 m 372 700 l S 72 600 m 200 600 l S 200 600 m 200 700 l S",
    ],
    ids=["only text", "one line", "stamp", "cells that are not rectangles"],
)
def test_page_without_a_complete_table_has_none(drawing: bytes) -> None:
    lines = [f"Knjiga {number} se vraća na vrijeme." for number in range(8)]

    assert find_tables(make_page(drawing, lines), DPI) == []
