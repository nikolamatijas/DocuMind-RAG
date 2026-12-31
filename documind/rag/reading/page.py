"""What a page looks like once it is read, whether from its own text or with OCR."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextLine:
    """One line or paragraph. The top is its distance from the page top, in points.

    Only a heading has a level, and 1 is the widest. The reading tool decides what a heading
    is and which level it has, so some can be missed.
    """

    text: str
    top: float
    heading_level: int | None = None


@dataclass(frozen=True)
class Table:
    """Cells by row, header included. Text of a merged cell is in every place that it covers.

    Without a header the first row is data, as in a table that continues from the page before.
    """

    rows: tuple[tuple[str, ...], ...]
    has_header: bool = False


@dataclass(frozen=True)
class Page:
    """Content of one page, with a signal that tells how far to trust it.

    Blocks are in reading order.

    The number is the physical page, counted from 1. The share goes from 0 to 1.
    """

    number: int
    blocks: tuple[TextLine | Table, ...]
    broken_character_share: float

    @property
    def text(self) -> str:
        """Everything on the page as plain text, one table cell after another."""
        parts: list[str] = []
        for block in self.blocks:
            if isinstance(block, Table):
                parts.extend(cell for row in block.rows for cell in row)
            else:
                parts.append(block.text)
        return "\n".join(parts)
