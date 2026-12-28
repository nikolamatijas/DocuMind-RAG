"""The errors that making vectors can end with."""


class EmbeddingError(Exception):
    """Vectors cannot be made. The positions, from 1, say which chunks are to blame, if known."""

    def __init__(self, message: str, chunk_positions: tuple[int, ...] = ()) -> None:
        positions = ", ".join(str(position) for position in chunk_positions)
        super().__init__(f"Chunks {positions}: {message}" if positions else message)
        self.chunk_positions = chunk_positions


class TextsRejectedError(EmbeddingError):
    """The model works, but it gave no vectors for these texts. At least one is to blame."""
