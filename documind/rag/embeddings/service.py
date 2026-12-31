"""Makes a vector for every chunk of a document."""

from dataclasses import dataclass

from documind.rag.chunking.service import TextChunk
from documind.rag.embeddings.errors import EmbeddingError, TextsRejectedError
from documind.rag.embeddings.interfaces import EmbeddingModel, Vector


@dataclass(frozen=True)
class ChunkEmbedder:
    """Sends chunks to the model in batches, which does not change the vectors."""

    model: EmbeddingModel
    batch_size: int = 32

    def embed(self, chunks: list[TextChunk]) -> list[Vector]:
        """Return the vectors in the order of the chunks.

        Raise EmbeddingError if any is missing, so that no chunk is lost silently.
        """
        texts = [chunk.text_for_embedding for chunk in chunks]
        vectors: list[Vector] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            try:
                vectors.extend(self.model.embed_chunks(batch))
            except TextsRejectedError as error:
                positions = self._find_rejected(batch, first_position=start + 1)
                raise EmbeddingError(str(error), positions) from error
        return vectors

    def _find_rejected(self, texts: list[str], first_position: int) -> tuple[int, ...]:
        """Send the texts one by one, because a failed batch does not say which one is to blame."""
        positions = []
        for position, text in enumerate(texts, start=first_position):
            try:
                self.model.embed_chunks([text])
            except TextsRejectedError:
                positions.append(position)
        return tuple(positions)
