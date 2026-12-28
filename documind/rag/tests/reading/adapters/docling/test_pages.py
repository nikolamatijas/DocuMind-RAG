"""The answers of Docling are written here, with invented text."""

from typing import Any

from documind.rag.reading.adapters.docling.pages import read_pages
from documind.rag.reading.page import Page, Table, TextLine

PAGE_HEIGHT = 800

# Any: these are pieces of JSON.
type Json = dict[str, Any]


def text(content: str, page: int = 1, label: str = "text", layer: str = "body") -> Json:
    """Return a text that starts 100 points below the top of its page."""
    return {
        "orig": content,
        "text": content,
        "label": label,
        "content_layer": layer,
        "children": [],
        "prov": [place(page, 0, len(content))],
    }


def place(page: int, start: int, end: int) -> Json:
    return {"page_no": page, "bbox": box(top=100), "charspan": [start, end]}


def box(top: int, height: int = 20, left: int = 50, right: int = 550) -> Json:
    """Return the edges of an item. Docling measures them from the bottom of the page."""
    return {
        "l": left,
        "r": right,
        "t": PAGE_HEIGHT - top,
        "b": PAGE_HEIGHT - top - height,
        "coord_origin": "BOTTOMLEFT",
    }


def at(item: Json, position: Json) -> Json:
    """Return the item moved to another place on its page."""
    return item | {"prov": [item["prov"][0] | {"bbox": position}]}


def table(
    rows: list[list[str]], page: int = 1, label: str = "table", header_cells: int = 0
) -> Json:
    """Return a table where Docling marked that many cells of the first row as a header."""
    grid = [
        [
            {"text": cell, "column_header": row_number == 0 and column < header_cells}
            for column, cell in enumerate(row)
        ]
        for row_number, row in enumerate(rows)
    ]
    return {
        "data": {"grid": grid},
        "label": label,
        "content_layer": "body",
        "children": [],
        "prov": [place(page, 0, 0)],
    }


def container(*children: str) -> Json:
    """Return a list or a picture, which only hold other items."""
    return {"content_layer": "body", "label": "list", "children": references(*children)}


def references(*names: str) -> list[Json]:
    return [{"$ref": f"#/{name}"} for name in names]


def make_document(order: list[str], page_count: int = 1, **collections: list[Json]) -> Json:
    """Return a document whose items are read in the given order."""
    pages = {str(number): {"size": {"height": PAGE_HEIGHT}} for number in range(1, page_count + 1)}
    return {"pages": pages, "body": {"children": references(*order)}, **collections}


def lines_of(page: Page) -> list[str]:
    return [block.text for block in page.blocks if isinstance(block, TextLine)]


def test_every_page_is_returned_in_order_even_without_text() -> None:
    # Eleven pages, because sorted as text "10" would come before "2".
    texts = [text("Tenth page.", page=10), text("Second page.", page=2)]

    pages = read_pages(make_document(["texts/0", "texts/1"], page_count=11, texts=texts))

    assert [page.number for page in pages] == list(range(1, 12))
    assert pages[0].blocks == ()
    assert lines_of(pages[1]) == ["Second page."]
    assert lines_of(pages[9]) == ["Tenth page."]


def test_text_and_tables_are_in_reading_order() -> None:
    document = make_document(
        ["texts/1", "tables/0", "texts/0"],
        texts=[text("End of the rules."), text("Books are returned within 21 days.")],
        tables=[table([["Type", "Period"], ["Book", ""]])],
    )

    assert read_pages(document)[0].blocks == (
        TextLine("Books are returned within 21 days.", top=100),
        Table((("Type", "Period"), ("Book", ""))),
        TextLine("End of the rules.", top=100),
    )


def test_table_has_a_header_only_when_the_whole_first_row_is_marked() -> None:
    rows = [["Type", "Period"], ["Book", "21 days"]]
    document = make_document(
        ["tables/0", "tables/1", "tables/2"],
        tables=[table(rows, header_cells=marked) for marked in (2, 1, 0)],
    )

    tables = [block for block in read_pages(document)[0].blocks if isinstance(block, Table)]

    assert [block.has_header for block in tables] == [True, False, False]


def test_heading_that_was_read_after_its_text_goes_back_above_it() -> None:
    document = make_document(
        ["texts/0", "tables/0", "texts/1"],
        texts=[
            at(text("The period depends on the type."), box(top=130)),
            at(text("Loan periods", label="section_header") | {"level": 1}, box(top=100)),
        ],
        tables=[at(table([["Type", "Period"], ["Book", "21 days"]]), box(top=160))],
    )

    assert read_pages(document)[0].blocks == (
        TextLine("Loan periods", top=100, heading_level=1),
        TextLine("The period depends on the type.", top=130),
        Table((("Type", "Period"), ("Book", "21 days"))),
    )


def test_order_does_not_change_when_blocks_are_side_by_side() -> None:
    left = {"left": 50, "right": 280}
    right = {"left": 320, "right": 550}
    document = make_document(
        ["texts/0", "texts/1", "texts/2", "texts/3"],
        texts=[
            at(text("Loan periods"), box(top=100, **left)),
            at(text("The period is 21 days."), box(top=130, **left)),
            at(text("Membership fee"), box(top=100, **right)),
            at(text("The fee is 10 euros."), box(top=130, **right)),
        ],
    )

    assert lines_of(read_pages(document)[0]) == [
        "Loan periods",
        "The period is 21 days.",
        "Membership fee",
        "The fee is 10 euros.",
    ]


def test_side_by_side_blocks_on_one_page_do_not_stop_the_correction_on_another() -> None:
    document = make_document(
        ["texts/0", "texts/1", "texts/2", "texts/3"],
        page_count=2,
        texts=[
            at(text("Director", page=1), box(top=100, left=320, right=550)),
            at(text("Date", page=1), box(top=95, left=50, right=280)),
            at(text("The period is 21 days.", page=2), box(top=130)),
            at(text("Loan periods", page=2), box(top=100)),
        ],
    )

    pages = read_pages(document)

    assert [lines_of(page) for page in pages] == [
        ["Director", "Date"],
        ["Loan periods", "The period is 21 days."],
    ]


def test_text_inside_lists_and_pictures_is_kept() -> None:
    document = make_document(
        ["groups/0", "pictures/0"],
        texts=[text("- first item"), text("RECEIVED")],
        groups=[container("texts/0")],
        pictures=[container("texts/1")],
    )

    assert lines_of(read_pages(document)[0]) == ["- first item", "RECEIVED"]


def test_numbering_of_headings_is_kept() -> None:
    heading = text("1.2 Loan periods", label="list_item") | {
        "text": "Loan periods",
        "marker": "1.2",
    }

    assert lines_of(read_pages(make_document(["texts/0"], texts=[heading]))[0]) == [
        "1.2 Loan periods"
    ]


def test_only_what_docling_labels_as_a_heading_has_a_level() -> None:
    texts = [
        text("Loan periods", label="section_header") | {"level": 2},
        text("Article 10.", label="text"),
        text("1. Books", label="list_item"),
        text("Library rules", label="page_header", layer="furniture"),
    ]
    order = ["texts/0", "texts/1", "texts/2", "texts/3"]

    page = read_pages(make_document(order, texts=texts))[0]

    assert page.blocks == (
        TextLine("Loan periods", top=100, heading_level=2),
        TextLine("Article 10.", top=100),
        TextLine("1. Books", top=100),
        TextLine("Library rules", top=100),
    )


def test_contents_are_left_out_but_headers_are_kept_for_later() -> None:
    document = make_document(
        ["texts/0", "tables/0", "texts/1"],
        texts=[
            text("Article 10.", label="page_header", layer="furniture"),
            text("Books are returned within 21 days."),
        ],
        tables=[table([["1. Loan periods", "3"]], label="document_index")],
    )

    assert lines_of(read_pages(document)[0]) == [
        "Article 10.",
        "Books are returned within 21 days.",
    ]


def test_paragraph_across_two_pages_is_split_so_that_each_part_has_its_page() -> None:
    first, second = "The period is extended if the book was not", "requested by another member."
    paragraph = text(f"{first} {second}")
    paragraph["prov"] = [
        place(1, 0, len(first)),
        place(2, len(first) + 1, len(first) + 1 + len(second)),
    ]

    pages = read_pages(make_document(["texts/0"], page_count=2, texts=[paragraph]))

    assert [lines_of(page) for page in pages] == [[first], [second]]


def test_share_of_broken_characters_is_counted_per_page() -> None:
    texts = [text("Due \ufffd\ufffd\ufffd", page=1), text("The period is 21 days.", page=2)]

    pages = read_pages(make_document(["texts/0", "texts/1"], page_count=2, texts=texts))

    assert [page.broken_character_share for page in pages] == [0.5, 0.0]
