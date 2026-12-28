"""Writes the line in front of a chunk, which tells the embedding model where it is from."""

from documind.rag.chunking.splitting import Fits, split_text

_LEVEL_SEPARATOR = " › "


def write_header(document_name: str, heading_path: tuple[str, ...], fits: Fits) -> str:
    """Return "document › heading › heading", without the outer headings if it is too long.

    The document name and the closest heading say the most about the chunk, so they stay.
    If even they do not fit, the end is cut.
    """
    header = _LEVEL_SEPARATOR.join((document_name, *heading_path))
    if fits(header):
        return header
    if len(heading_path) > 1:
        return write_header(document_name, heading_path[1:], fits)
    return split_text(header, fits)[0]
