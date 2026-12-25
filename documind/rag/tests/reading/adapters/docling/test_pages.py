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
    return {"page_no": page, "bbox": {"t": PAGE_HEIGHT - 100}, "charspan": [start, end]}


def table(rows: list[list[str]], page: int = 1, label: str = "table") -> Json:
    return {
        "data": {"grid": [[{"text": cell} for cell in row] for row in rows]},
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
    texts = [text("Deseta strana.", page=10), text("Druga strana.", page=2)]

    pages = read_pages(make_document(["texts/0", "texts/1"], page_count=11, texts=texts))

    assert [page.number for page in pages] == list(range(1, 12))
    assert pages[0].blocks == ()
    assert lines_of(pages[1]) == ["Druga strana."]
    assert lines_of(pages[9]) == ["Deseta strana."]


def test_text_and_tables_are_in_reading_order() -> None:
    document = make_document(
        ["texts/1", "tables/0", "texts/0"],
        texts=[text("Kraj pravila."), text("Rok za povrat je 21 dan.")],
        tables=[table([["Vrsta", "Rok"], ["Knjiga", ""]])],
    )

    assert read_pages(document)[0].blocks == (
        TextLine("Rok za povrat je 21 dan.", top=100),
        Table((("Vrsta", "Rok"), ("Knjiga", ""))),
        TextLine("Kraj pravila.", top=100),
    )


def test_text_inside_lists_and_pictures_is_kept() -> None:
    document = make_document(
        ["groups/0", "pictures/0"],
        texts=[text("- prva stavka"), text("PRIMLJENO")],
        groups=[container("texts/0")],
        pictures=[container("texts/1")],
    )

    assert lines_of(read_pages(document)[0]) == ["- prva stavka", "PRIMLJENO"]


def test_numbering_of_headings_is_kept() -> None:
    heading = text("1.2 Rokovi", label="list_item") | {"text": "Rokovi", "marker": "1.2"}

    assert lines_of(read_pages(make_document(["texts/0"], texts=[heading]))[0]) == ["1.2 Rokovi"]


def test_contents_are_left_out_but_headers_are_kept_for_later() -> None:
    document = make_document(
        ["texts/0", "tables/0", "texts/1"],
        texts=[
            text("Član 10.", label="page_header", layer="furniture"),
            text("Rok za povrat je 21 dan."),
        ],
        tables=[table([["1. Rokovi", "3"]], label="document_index")],
    )

    assert lines_of(read_pages(document)[0]) == ["Član 10.", "Rok za povrat je 21 dan."]


def test_paragraph_across_two_pages_is_split_so_that_each_part_has_its_page() -> None:
    first, second = "Rok se produžava ako knjigu nije", "tražio drugi korisnik."
    paragraph = text(f"{first} {second}")
    paragraph["prov"] = [
        place(1, 0, len(first)),
        place(2, len(first) + 1, len(first) + 1 + len(second)),
    ]

    pages = read_pages(make_document(["texts/0"], page_count=2, texts=[paragraph]))

    assert [lines_of(page) for page in pages] == [[first], [second]]


def test_share_of_broken_characters_is_counted_per_page() -> None:
    texts = [text("Rok \ufffd\ufffd\ufffd", page=1), text("Rok je 21 dan.", page=2)]

    pages = read_pages(make_document(["texts/0", "texts/1"], page_count=2, texts=texts))

    assert [page.broken_character_share for page in pages] == [0.5, 0.0]
