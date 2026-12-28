"""Divides a document into sections: a heading, and everything below it up to the next one."""

from dataclasses import dataclass

from documind.rag.reading.page import Page, Table, TextLine


@dataclass(frozen=True)
class SectionBlock:
    """A paragraph or a table, with the page that it is on."""

    page_number: int
    block: TextLine | Table


@dataclass(frozen=True)
class Section:
    """A part of the document with its headings, from the widest to the closest one.

    The headings are not repeated in the blocks. They are empty when no heading applies.
    """

    heading_path: tuple[str, ...]
    blocks: tuple[SectionBlock, ...]


@dataclass(frozen=True)
class _HeadingWithBlocks:
    """What stands below one heading. Only the start of the document has no heading."""

    heading: SectionBlock | None
    blocks: tuple[SectionBlock, ...]


def split_into_sections(pages: list[Page]) -> list[Section]:
    """Return the sections in order. Every text of the document is in a path or in a block.

    A heading applies to everything below it, until one of the same or a wider level.

    A heading with nothing below it also goes into the path of the next section. At the end of
    the document there is no next section, so there it becomes the text of its own one.
    """
    sections = []
    parents: list[SectionBlock] = []
    headings_without_text: list[SectionBlock] = []

    for part in _divide_by_headings(pages):
        if part.heading is None:
            sections.append(Section(heading_path=(), blocks=part.blocks))
            continue

        heading = part.heading
        parents = [parent for parent in parents if _level(parent) < _level(heading)]
        if part.blocks:
            with_text = [parent for parent in parents if parent not in headings_without_text]
            path = [*with_text, *headings_without_text, heading]
            sections.append(Section(tuple(placed.block.text for placed in path), part.blocks))
            headings_without_text = []
        else:
            headings_without_text.append(heading)
        parents.append(heading)

    if headings_without_text:
        sections.append(Section(heading_path=(), blocks=tuple(headings_without_text)))
    return sections


def _divide_by_headings(pages: list[Page]) -> list[_HeadingWithBlocks]:
    parts = []
    heading = None
    blocks: list[SectionBlock] = []
    for page in pages:
        for block in page.blocks:
            placed = SectionBlock(page.number, block)
            if isinstance(block, TextLine) and block.heading_level is not None:
                if heading or blocks:
                    parts.append(_HeadingWithBlocks(heading, tuple(blocks)))
                heading, blocks = placed, []
            else:
                blocks.append(placed)
    if heading or blocks:
        parts.append(_HeadingWithBlocks(heading, tuple(blocks)))
    return parts


def _level(heading: SectionBlock) -> int:
    return heading.block.heading_level
