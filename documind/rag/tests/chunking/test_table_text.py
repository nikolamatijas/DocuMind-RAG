from documind.rag.chunking.table_text import cell_texts_by_row, join_cells
from documind.rag.reading.page import Table


def test_every_row_has_the_column_names() -> None:
    table = Table((("Type", "Period"), ("Book", "21 days"), ("Magazine", "7 days")), True)

    assert cell_texts_by_row(table) == [
        ("Type: Book", "Period: 21 days"),
        ("Type: Magazine", "Period: 7 days"),
    ]


def test_first_row_is_data_when_the_table_has_no_header() -> None:
    table = Table((("Book", "21 days"), ("Magazine", "7 days")), has_header=False)

    assert cell_texts_by_row(table) == [("Book", "21 days"), ("Magazine", "7 days")]


def test_column_without_a_name_has_only_the_value() -> None:
    table = Table((("", "Period"), ("Book", "21 days")), has_header=True)

    assert cell_texts_by_row(table) == [("Book", "Period: 21 days")]


def test_empty_cells_and_rows_are_left_out() -> None:
    table = Table((("Type", "Period"), ("Book", ""), ("", "")), has_header=True)

    assert cell_texts_by_row(table) == [("Type: Book",)]


def test_text_of_a_table_with_only_a_header_is_kept() -> None:
    table = Table((("Type", "Period"),), has_header=True)

    assert cell_texts_by_row(table) == [("Type", "Period")]


def test_row_is_written_as_one_line() -> None:
    assert join_cells(["Type: Book", "Period: 21 days"]) == "Type: Book; Period: 21 days"
