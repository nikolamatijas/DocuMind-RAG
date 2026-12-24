"""What a page looks like once it is read, whether from its own text or with OCR."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextLine:
    """One line of running text. The top is its distance from the page top, in points."""

    text: str
    top: float


@dataclass(frozen=True)
class Table:
    """Cells by row, header included. Line breaks inside a cell are kept."""

    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class PdfPage:
    """Content embedded in one page, with a signal that tells how far to trust it.

    Blocks go from top to bottom.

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
