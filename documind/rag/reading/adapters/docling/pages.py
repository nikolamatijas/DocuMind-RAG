"""Turns Docling's answer into our pages.

The answer lists texts and tables separately. "body" says in which order they are read:

    {
        "body": {"children": [{"$ref": "#/texts/0"}, {"$ref": "#/tables/0"}]},
        "texts": [
            {
                "orig": "1.2 Rokovi",
                "label": "section_header",
                "level": 2,
                "prov": [{"page_no": 3, "charspan": [0, 10], ...}],
            }
        ],
        "tables": [
            {
                "data": {"grid": [[{"text": "Knjiga", "column_header": False}, ...], ...]},
                "prov": [...],
            }
        ],
        "pages": {"3": {"size": {"height": 842}}},
    }

"prov" says where an item is. A paragraph that continues on the next page has two places.
Its "bbox" has the edges of the item: {"l": 50, "r": 550, "t": 700, "b": 680}.
"""

import logging
from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import combinations
from typing import Any

from documind.rag.reading.page import Page, Table, TextLine

logger = logging.getLogger(__name__)

# Any: the answer is JSON, and only the few fields that are read here matter.
type Json = dict[str, Any]

# Docling puts this in place of a letter that the font does not explain.
_BROKEN_CHARACTER = "\ufffd"


@dataclass(frozen=True)
class _PlacedBlock:
    """A block and its edges on the page, in points from the bottom left corner."""

    block: TextLine | Table
    left: float
    right: float
    top: float
    bottom: float

    def is_beside(self, other: _PlacedBlock) -> bool:
        same_height = self.bottom < other.top and other.bottom < self.top
        apart = self.right <= other.left or other.right <= self.left
        return same_height and apart


def read_pages(document: Json) -> list[Page]:
    """Return every page in order, also the empty ones."""
    blocks_by_page: dict[int, list[_PlacedBlock]] = {
        int(number): [] for number in document["pages"]
    }
    for item in _items_in_reading_order(document, document["body"]):
        for page_number, block in _read_item(document, item):
            blocks_by_page[page_number].append(block)
    return [
        _make_page(number, _from_top_to_bottom(blocks))
        for number, blocks in sorted(blocks_by_page.items())
    ]


def _from_top_to_bottom(blocks: list[_PlacedBlock]) -> list[TextLine | Table]:
    """Correct the order, because Docling sometimes reads a heading after its text.

    With blocks side by side the order of Docling stays: sorting would mix the columns.
    """
    has_columns = any(first.is_beside(second) for first, second in combinations(blocks, 2))
    if not has_columns:
        blocks = sorted(blocks, key=lambda placed: placed.top, reverse=True)
    return [placed.block for placed in blocks]


def _place(block: TextLine | Table, box: Json) -> _PlacedBlock:
    return _PlacedBlock(block, left=box["l"], right=box["r"], top=box["t"], bottom=box["b"])


def _items_in_reading_order(document: Json, parent: Json) -> Iterator[Json]:
    """Go through lists and pictures too, because a scan can have text inside a picture."""
    for child in parent["children"]:
        # "#/texts/3" is the item number 3 in the list "texts".
        _, list_name, index = child["$ref"].split("/")
        item = document[list_name][int(index)]
        yield item
        yield from _items_in_reading_order(document, item)


def _read_item(document: Json, item: Json) -> Iterator[tuple[int, _PlacedBlock]]:
    """Yield what the item has on each page. Lists and pictures have nothing of their own.

    What Docling takes for a header or footer is kept too, because it can be a heading at
    the top of the page. Lines that really repeat are removed later.
    """
    is_text = "orig" in item
    is_table = "data" in item
    # A table of contents names every topic and answers nothing. The ones that Docling
    # does not recognise are removed later.
    is_contents = item["label"] == "document_index"

    if is_text:
        yield from _read_text(document, item)
    elif is_table and not is_contents:
        yield from _read_table(item)


def _read_text(document: Json, item: Json) -> Iterator[tuple[int, _PlacedBlock]]:
    """Yield one part for each page, because a citation needs the page of each part."""
    heading_level = item["level"] if item["label"] == "section_header" else None
    for place in item["prov"]:
        page_number = place["page_no"]
        start, end = place["charspan"]
        # "orig" has the numbering of headings and lists, the field "text" does not.
        text = item["orig"][start:end].strip()
        # Docling measures from the bottom of the page, we measure from the top.
        page_height = document["pages"][str(page_number)]["size"]["height"]
        top = page_height - place["bbox"]["t"]
        if text:
            yield page_number, _place(TextLine(text, top, heading_level), place["bbox"])


def _read_table(item: Json) -> Iterator[tuple[int, _PlacedBlock]]:
    """Yield the table with its page. A merged cell is repeated in every place that it covers."""
    page_number = item["prov"][0]["page_no"]
    grid = item["data"]["grid"]
    rows = tuple(tuple(cell["text"] for cell in row) for row in grid)
    if rows:
        # Docling marks single cells too, but on scans those are data and not column names.
        has_header = all(cell["column_header"] for cell in grid[0])
        yield page_number, _place(Table(rows, has_header), item["prov"][0]["bbox"])
    else:
        logger.warning("Docling found a table without cells page=%d", page_number)


def _make_page(number: int, blocks: list[TextLine | Table]) -> Page:
    page = Page(number=number, blocks=tuple(blocks), broken_character_share=0.0)
    characters = "".join(page.text.split())
    if not characters:
        return page
    broken_count = characters.count(_BROKEN_CHARACTER)
    return replace(page, broken_character_share=broken_count / len(characters))
