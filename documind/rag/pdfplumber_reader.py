"""PDF reading with pdfplumber. No other module imports the library."""

import unicodedata
from io import BytesIO
from typing import Any

import pdfplumber
from pdfminer.psexceptions import PSException
from pdfplumber.page import Page
from pdfplumber.utils.exceptions import MalformedPDFException, PdfminerException

from documind.rag.extraction import PdfPage, PdfReadError, Table, TextLine
from documind.rag.page_geometry import Box, covered_share

# In points. Filled shapes thinner than this are table lines, others are backgrounds.
_MAX_LINE_WIDTH = 2


class PdfplumberReader:
    """Implements PdfReader."""

    def read_pages(self, content: bytes) -> list[PdfPage]:
        pages: list[PdfPage] = []
        try:
            with pdfplumber.open(BytesIO(content)) as pdf:
                for page in pdf.pages:
                    pages.append(_read_page(page))
                    # Parsed characters stay cached otherwise, for every page of the file.
                    page.close()
        except (PdfminerException, MalformedPDFException, PSException) as error:
            raise PdfReadError(f"Cannot read the PDF: {type(error).__name__}") from error
        if not pages:
            raise PdfReadError("The PDF has no pages.")
        return pages


def _read_page(page: Page) -> PdfPage:
    characters = [char["text"] for char in page.chars if not char["text"].isspace()]
    broken = sum(_is_broken(character) for character in characters)
    images = [Box(image["x0"], image["top"], image["x1"], image["bottom"]) for image in page.images]
    return PdfPage(
        number=page.page_number,
        blocks=_read_blocks(page),
        image_share=covered_share(Box(*page.bbox), images),
        broken_character_share=broken / len(characters) if characters else 0.0,
    )


def _read_blocks(page: Page) -> tuple[TextLine | Table, ...]:
    tables = page.filter(_is_not_background).find_tables()

    def is_outside_tables(item: dict[str, Any]) -> bool:
        x = (item["x0"] + item["x1"]) / 2
        y = (item["top"] + item["bottom"]) / 2
        return not any(
            x0 <= x <= x1 and top <= y <= bottom for x0, top, x1, bottom in (t.bbox for t in tables)
        )

    blocks: list[tuple[float, TextLine | Table]] = [
        (table.bbox[1], Table(tuple(tuple(cell or "" for cell in row) for row in table.extract())))
        for table in tables
    ]
    blocks += [
        (line["top"], TextLine(text=line["text"], top=line["top"]))
        for line in page.filter(is_outside_tables).extract_text_lines(return_chars=False)
    ]
    return tuple(block for _, block in sorted(blocks, key=lambda item: item[0]))


# Any: pdfplumber describes every shape and letter as an untyped dict.
def _is_not_background(item: dict[str, Any]) -> bool:
    """Leave out shading, whose edges would otherwise be taken for table lines."""
    is_filled_only = item.get("fill") and not item.get("stroke")
    return not (
        item["object_type"] in ("rect", "curve")
        and is_filled_only
        and min(item["width"], item["height"]) >= _MAX_LINE_WIDTH
    )


def _is_broken(character: str) -> bool:
    """Tell whether the font gave no usable letter; pdfplumber then returns "(cid:79)"."""
    return character.startswith("(cid:") or any(
        letter == "\ufffd" or unicodedata.category(letter) == "Co" for letter in character
    )
