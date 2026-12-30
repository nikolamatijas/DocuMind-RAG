"""Describes how documents are processed, so that a change of it can be noticed later."""

import hashlib
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

_RAG_DIRECTORY = Path(__file__).parents[1]
# The steps that decide what the chunks and their vectors look like.
PROCESSING_CODE = tuple(_RAG_DIRECTORY / step for step in ("reading", "chunking", "embeddings"))


@dataclass(frozen=True)
class ProcessingSettings:
    """Everything that changes the chunks or the vectors, except the document itself."""

    max_text_tokens: int
    max_header_tokens: int
    embedding_model: str
    reading_tool: str
    code_hash: str

    def describe(self, document_name: str) -> dict[str, str | int]:
        """Return what is stored with a version. The name is a part of the text for embedding."""
        return {"document_name": document_name, **asdict(self)}


def hash_code(directories: Iterable[Path]) -> str:
    """Return a value that changes with any edit of the Python files, even of a comment."""
    code = hashlib.sha256()
    for directory in directories:
        for path in sorted(directory.rglob("*.py")):
            code.update(path.relative_to(directory.parent).as_posix().encode())
            # Git can write other line ends on another computer, and the code is still the same.
            code.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return code.hexdigest()
