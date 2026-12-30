import datetime

import pytest
from django.db import DataError, IntegrityError, connection

from documind.documents.enums import DateSource
from documind.documents.models import EMBEDDING_DIMENSIONS, Chunk, Document, DocumentVersion

pytestmark = pytest.mark.django_db


@pytest.fixture
def document() -> Document:
    return Document.objects.create(title="Example handbook")


def create_version(document: Document, **overrides: object) -> DocumentVersion:
    fields: dict[str, object] = {
        "number": 1,
        "file_name": "handbook.pdf",
        "checksum_sha256": "a" * 64,
        "document_date": datetime.date(2025, 1, 1),
        "date_source": DateSource.MANUAL,
        "processing_settings": {"max_text_tokens": 450},
    }
    return DocumentVersion.objects.create(document=document, **(fields | overrides))


def create_chunk(version: DocumentVersion, **overrides: object) -> Chunk:
    fields: dict[str, object] = {
        "position": 1,
        "text": "Employees have 20 days of leave.",
        "header": "Example handbook › Leave",
        "heading_path": ["Leave"],
        "page_start": 3,
        "page_end": 3,
        "embedding": [0.5] * EMBEDDING_DIMENSIONS,
        "embedding_model": "example-model",
    }
    return Chunk.objects.create(document_version=version, **(fields | overrides))


def test_pgvector_extension_is_enabled_by_migrations() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")

        assert cursor.fetchone() == (1,)


def test_version_number_is_unique_per_document(document: Document) -> None:
    create_version(document, number=1)

    with pytest.raises(IntegrityError, match="document_version_unique_number"):
        create_version(document, number=1)


def test_document_has_at_most_one_active_version(document: Document) -> None:
    create_version(document, number=1, is_active=True)

    with pytest.raises(IntegrityError, match="document_version_single_active"):
        create_version(document, number=2, is_active=True)


def test_document_keeps_inactive_versions_next_to_the_active_one(document: Document) -> None:
    create_version(document, number=1)
    create_version(document, number=2)
    create_version(document, number=3, is_active=True)

    assert document.versions.count() == 3


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"number": 0}, "document_version_number_positive"),
        ({"checksum_sha256": "not-a-checksum"}, "document_version_checksum_format"),
        ({"date_source": "guess"}, "document_version_date_source_valid"),
    ],
)
def test_database_rejects_invalid_values(
    document: Document, overrides: dict[str, object], constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        create_version(document, **overrides)


def test_version_keeps_the_settings_it_was_processed_with(document: Document) -> None:
    settings = {"embedding_model": "example-model", "max_text_tokens": 450}
    version = create_version(document, processing_settings=settings)

    version.refresh_from_db()

    assert version.processing_settings == settings


def test_version_must_have_the_settings_it_was_processed_with(document: Document) -> None:
    with pytest.raises(IntegrityError, match="processing_settings"):
        create_version(document, processing_settings=None)


def test_chunk_keeps_its_headings_and_vector(document: Document) -> None:
    embedding = [0.25, -0.5] * (EMBEDDING_DIMENSIONS // 2)
    chunk = create_chunk(
        create_version(document), heading_path=["Working time", "Leave"], embedding=embedding
    )

    chunk.refresh_from_db()

    assert chunk.heading_path == ["Working time", "Leave"]
    assert chunk.embedding == embedding


def test_chunk_can_be_without_headings(document: Document) -> None:
    chunk = create_chunk(create_version(document), heading_path=[])

    chunk.refresh_from_db()

    assert chunk.heading_path == []


def test_chunk_position_is_unique_only_within_a_version(document: Document) -> None:
    first = create_version(document, number=1)
    second = create_version(document, number=2)
    create_chunk(first, position=1)
    create_chunk(second, position=1)

    with pytest.raises(IntegrityError, match="chunk_unique_position"):
        create_chunk(first, position=1)


def test_chunks_are_deleted_with_their_version(document: Document) -> None:
    version = create_version(document)
    create_chunk(version)

    version.delete()

    assert not Chunk.objects.exists()


def test_database_rejects_a_vector_of_another_size(document: Document) -> None:
    version = create_version(document)

    with pytest.raises(DataError, match="dimensions"):
        create_chunk(version, embedding=[0.5] * (EMBEDDING_DIMENSIONS - 1))


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"position": 0}, "chunk_position_positive"),
        ({"page_start": 0}, "chunk_page_range_valid"),
        ({"page_start": 4, "page_end": 3}, "chunk_page_range_valid"),
        ({"text": ""}, "chunk_text_not_empty"),
        ({"embedding_model": ""}, "chunk_embedding_model_not_empty"),
    ],
)
def test_database_rejects_an_invalid_chunk(
    document: Document, overrides: dict[str, object], constraint: str
) -> None:
    version = create_version(document)

    with pytest.raises(IntegrityError, match=constraint):
        create_chunk(version, **overrides)
