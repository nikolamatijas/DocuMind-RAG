"""Finds the chunks whose meaning is the closest to a question."""

from dataclasses import dataclass

from django.db.models import QuerySet
from pgvector.django import CosineDistance

from documind.documents.models import Chunk, Document
from documind.rag.embeddings.interfaces import EmbeddingModel


@dataclass(frozen=True)
class FoundChunk:
    """A chunk with what is needed to show where its text comes from."""

    chunk_id: int
    file_name: str
    page_start: int
    page_end: int
    text: str


@dataclass(frozen=True)
class SemanticSearch:
    """Compares the vector of a question with the vectors of chunks."""

    model: EmbeddingModel
    # As it is stored with the chunks. Vectors of different models cannot be compared.
    model_name: str

    def search(
        self, question: str, documents: QuerySet[Document], max_results: int
    ) -> list[FoundChunk]:
        """Return the closest chunks of the active versions of the documents, the closest first.

        Raise EmbeddingError if the question gets no vector, because that is not the same as
        finding nothing.
        """
        # The model prepares a question and a chunk in the same way.
        [question_vector] = self.model.embed_chunks([question])
        rows = (
            Chunk.objects.filter(
                document_version__is_active=True,
                document_version__document__in=documents,
                embedding_model=self.model_name,
            )
            # The ID keeps the order the same in every run when two chunks are equally close.
            .order_by(CosineDistance("embedding", question_vector), "pk")
            .values_list("pk", "document_version__file_name", "page_start", "page_end", "text")
        )
        return [FoundChunk(*row) for row in rows[:max_results]]
