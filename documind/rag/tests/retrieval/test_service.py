"""The database is real. The embedding model is replaced."""

import datetime

import pytest

from documind.documents.availability import available_documents
from documind.documents.enums import DateSource
from documind.documents.models import EMBEDDING_DIMENSIONS, Chunk, Document, DocumentVersion
from documind.rag.embeddings.errors import EmbeddingError
from documind.rag.embeddings.interfaces import Vector
from documind.rag.retrieval.service import FoundChunk, SemanticSearch

pytestmark = pytest.mark.django_db


def make_vector(x: float, y: float) -> Vector:
    """Return a vector whose direction is easy to see, because the other numbers are zero."""
    return [x, y] + [0.0] * (EMBEDDING_DIMENSIONS - 2)


class FakeModel:
    """Gives every question a vector in the direction of the first number."""

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        return [make_vector(1, 0) for _ in texts]


class BrokenModel:
    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        raise EmbeddingError("The model cannot be reached.")


def create_version(title: str, *, number: int = 1, is_active: bool = True) -> DocumentVersion:
    document, _ = Document.objects.get_or_create(title=title)
    return DocumentVersion.objects.create(
        document=document,
        number=number,
        file_name=f"{title}.pdf",
        checksum_sha256=str(number) * 64,
        document_date=datetime.date(2025, 1, 1),
        date_source=DateSource.MANUAL,
        is_active=is_active,
        processing_settings={},
    )


def create_chunk(
    version: DocumentVersion, text: str, vector: Vector, *, embedding_model: str = "example-model"
) -> Chunk:
    return Chunk.objects.create(
        document_version=version,
        position=version.chunks.count() + 1,
        text=text,
        header="",
        heading_path=[],
        page_start=3,
        page_end=4,
        embedding=vector,
        embedding_model=embedding_model,
    )


def found_texts(max_results: int = 20) -> list[str]:
    search = SemanticSearch(FakeModel(), "example-model")
    results = search.search("How long is the leave?", available_documents(), max_results)
    return [result.text for result in results]


def test_closest_chunks_come_first() -> None:
    version = create_version("rules")
    create_chunk(version, "opposite", make_vector(-1, 0))
    create_chunk(version, "same direction", make_vector(1, 0))
    create_chunk(version, "similar direction", make_vector(1, 1))

    assert found_texts() == ["same direction", "similar direction", "opposite"]


def test_length_of_a_vector_does_not_matter() -> None:
    version = create_version("rules")
    create_chunk(version, "short, other direction", make_vector(1, 0.5))
    create_chunk(version, "long, same direction", make_vector(100, 0))

    assert found_texts() == ["long, same direction", "short, other direction"]


def test_equally_close_chunks_are_ordered_by_id() -> None:
    version = create_version("rules")
    for text in ("first", "second", "third"):
        create_chunk(version, text, make_vector(1, 0))
    # An updated row moves in the table, so without the ID it would come last.
    Chunk.objects.filter(text="first").update(header="changed")

    assert found_texts() == ["first", "second", "third"]


def test_number_of_results_is_limited() -> None:
    version = create_version("rules")
    for text in ("first", "second", "third"):
        create_chunk(version, text, make_vector(1, 0))

    assert found_texts(max_results=2) == ["first", "second"]


def test_result_says_where_the_text_comes_from() -> None:
    chunk = create_chunk(create_version("rules"), "20 days", make_vector(1, 0))

    results = SemanticSearch(FakeModel(), "example-model").search(
        "How long is the leave?", available_documents(), max_results=1
    )

    assert results == [FoundChunk(chunk.pk, "rules.pdf", page_start=3, page_end=4, text="20 days")]


def test_old_version_is_not_searched() -> None:
    create_chunk(create_version("rules", number=1, is_active=False), "old", make_vector(1, 0))
    create_chunk(create_version("rules", number=2), "new", make_vector(1, 1))

    assert found_texts() == ["new"]


def test_vectors_of_another_model_are_not_searched() -> None:
    version = create_version("rules")
    create_chunk(version, "other model", make_vector(1, 0), embedding_model="other-model")
    create_chunk(version, "this model", make_vector(1, 1))

    assert found_texts() == ["this model"]


def test_unavailable_document_does_not_take_a_place_among_the_results() -> None:
    create_chunk(create_version("hidden"), "hidden", make_vector(1, 0))
    create_chunk(create_version("rules"), "available", make_vector(1, 1))

    results = SemanticSearch(FakeModel(), "example-model").search(
        "How long is the leave?", Document.objects.filter(title="rules"), max_results=1
    )

    assert [result.text for result in results] == ["available"]


def test_failed_model_is_an_error_and_not_an_empty_result() -> None:
    with pytest.raises(EmbeddingError, match="cannot be reached"):
        SemanticSearch(BrokenModel(), "example-model").search(
            "How long is the leave?", available_documents(), max_results=20
        )
