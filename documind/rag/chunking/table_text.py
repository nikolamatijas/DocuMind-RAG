"""Writes tables as text, so that every row makes sense on its own."""

from collections.abc import Iterable

from documind.rag.reading.page import Table

CELL_SEPARATOR = "; "


def cell_texts_by_row(table: Table) -> list[tuple[str, ...]]:
    """Return "column: value" for every filled cell, or only the value if there is no name.

    The cells stay apart, because a row that is too long for one chunk is split between them.
    """
    # A header alone has no rows to give names to, but its text must not be lost.
    if not table.has_header or len(table.rows) == 1:
        no_names = ("",) * len(table.rows[0])
        return _name_cells(no_names, table.rows)
    header, *rows = table.rows
    return _name_cells(header, rows)


def join_cells(cell_texts: Iterable[str]) -> str:
    """Return a row, or a part of it, as one line."""
    return CELL_SEPARATOR.join(cell_texts)


def _name_cells(names: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> list[tuple[str, ...]]:
    named_rows = [
        tuple(
            f"{name}: {value}" if name else value
            for name, value in zip(names, row, strict=True)
            if value
        )
        for row in rows
    ]
    return [row for row in named_rows if row]
