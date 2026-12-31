"""Divides a document into chunks, the pieces of text that search finds."""

from collections.abc import Callable
from dataclasses import dataclass

from documind.rag.chunking.header import write_header
from documind.rag.chunking.sections import Section, SectionBlock, split_into_sections
from documind.rag.chunking.splitting import Fits, split_row, split_text
from documind.rag.chunking.table_text import cell_texts_by_row, join_cells
from documind.rag.reading.page import Page, Table

_LINE_SEPARATOR = "\n"


@dataclass(frozen=True)
class ChunkLimits:
    """How long a chunk can be. The text and the header have separate limits."""

    max_text_tokens: int = 450
    max_header_tokens: int = 50


@dataclass(frozen=True)
class TextChunk:
    """A part of one section. The header is only for the embedding, never for a citation."""

    text: str
    header: str
    heading_path: tuple[str, ...]
    page_start: int
    page_end: int

    @property
    def text_for_embedding(self) -> str:
        return f"{self.header}{_LINE_SEPARATOR}{self.text}"


@dataclass(frozen=True)
class _Piece:
    """A paragraph, a table or a part of one, never longer than a chunk."""

    text: str
    page_number: int


@dataclass(frozen=True)
class DocumentChunker:
    """Makes chunks, with tokens counted by the given function."""

    count_tokens: Callable[[str], int]
    limits: ChunkLimits = ChunkLimits()

    def split(self, pages: list[Page], document_name: str) -> list[TextChunk]:
        """Return the chunks in the order of the document. A chunk never has two sections."""
        chunks = []
        for section in split_into_sections(pages):
            header = write_header(document_name, section.heading_path, self._header_fits)
            for pieces in _pack_section(section, self._text_fits):
                chunk = TextChunk(
                    text=_join(pieces),
                    header=header,
                    heading_path=section.heading_path,
                    page_start=pieces[0].page_number,
                    page_end=pieces[-1].page_number,
                )
                chunks.append(chunk)
        return chunks

    def _text_fits(self, text: str) -> bool:
        return self.count_tokens(text) <= self.limits.max_text_tokens

    def _header_fits(self, header: str) -> bool:
        return self.count_tokens(header) <= self.limits.max_header_tokens


def _pack_section(section: Section, fits: Fits) -> list[list[_Piece]]:
    """Put neighbouring pieces into one chunk until the next one would not fit."""
    chunks = []
    current: list[_Piece] = []
    for block in section.blocks:
        for piece in _split_block(block, fits):
            if current and not fits(_join([*current, piece])):
                chunks.append(current)
                current = []
            current.append(piece)
    if current:
        chunks.append(current)
    return chunks


def _split_block(placed: SectionBlock, fits: Fits) -> list[_Piece]:
    block = placed.block
    if isinstance(block, Table):
        texts = _split_table(block, fits)
    else:
        texts = split_text(block.text, fits)
    return [_Piece(text, placed.page_number) for text in texts]


def _split_table(table: Table, fits: Fits) -> list[str]:
    """Return a table that fits into one chunk as one text, so that it is never split."""
    rows = cell_texts_by_row(table)
    if not rows:
        return []
    whole = _LINE_SEPARATOR.join(join_cells(row) for row in rows)
    if fits(whole):
        return [whole]
    return [part for row in rows for part in split_row(row, fits)]


def _join(pieces: list[_Piece]) -> str:
    return _LINE_SEPARATOR.join(piece.text for piece in pieces)
