import pytest

from documind.rag.chunking.service import TextChunk
from documind.rag.embeddings.errors import EmbeddingError, TextsRejectedError
from documind.rag.embeddings.interfaces import Vector
from documind.rag.embeddings.service import ChunkEmbedder


class FakeModel:
    """Makes a vector from the number at the end of a text, and refuses the given numbers."""

    def __init__(self, rejected: tuple[int, ...] = ()) -> None:
        self.rejected = rejected
        self.batches: list[list[str]] = []

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        self.batches.append(texts)
        numbers = [int(text.split()[-1]) for text in texts]
        if any(number in self.rejected for number in numbers):
            raise TextsRejectedError("The model refused.")
        return [[float(number)] for number in numbers]


class UnreachableModel:
    def __init__(self) -> None:
        self.calls = 0

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        self.calls += 1
        raise EmbeddingError("The model cannot be reached.")


def make_chunks(count: int) -> list[TextChunk]:
    return [
        TextChunk(
            text=f"Rule {number}",
            header="Library rules › Loans",
            heading_path=("Loans",),
            page_start=1,
            page_end=1,
        )
        for number in range(1, count + 1)
    ]


def test_vectors_are_in_the_order_of_the_chunks_across_batches() -> None:
    model = FakeModel()

    vectors = ChunkEmbedder(model, batch_size=2).embed(make_chunks(5))

    assert vectors == [[1.0], [2.0], [3.0], [4.0], [5.0]]
    assert [len(batch) for batch in model.batches] == [2, 2, 1]


def test_header_is_embedded_together_with_the_text() -> None:
    model = FakeModel()

    ChunkEmbedder(model).embed(make_chunks(1))

    assert model.batches == [["Library rules › Loans\nRule 1"]]


def test_document_without_chunks_has_no_vectors() -> None:
    assert ChunkEmbedder(FakeModel()).embed([]) == []


def test_error_names_every_chunk_to_blame_in_the_failed_batch() -> None:
    embedder = ChunkEmbedder(FakeModel(rejected=(4, 6)), batch_size=3)

    with pytest.raises(EmbeddingError, match=r"^Chunks 4, 6: The model refused\.$") as caught:
        embedder.embed(make_chunks(9))

    assert caught.value.chunk_positions == (4, 6)


def test_chunks_are_not_tried_one_by_one_when_the_model_cannot_be_reached() -> None:
    model = UnreachableModel()

    with pytest.raises(EmbeddingError, match="cannot be reached") as caught:
        ChunkEmbedder(model).embed(make_chunks(3))

    assert caught.value.chunk_positions == ()
    assert model.calls == 1
