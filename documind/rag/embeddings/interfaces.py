"""Tools that can be replaced. Libraries and their errors stay behind these."""

from typing import Protocol

type Vector = list[float]


class EmbeddingModel(Protocol):
    """Turns texts into vectors that are close to each other when the meaning is similar."""

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        """Return one vector for each text, in the same order.

        Raise TextsRejectedError if a text is to blame, and EmbeddingError for anything else.
        A text that is too long is an error, because it must not be cut without anyone knowing.
        """
        ...
