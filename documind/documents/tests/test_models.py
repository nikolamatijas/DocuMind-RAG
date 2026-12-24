import datetime

import pytest
from django.db import IntegrityError, connection

from documind.documents.enums import DateSource
from documind.documents.models import Document, DocumentVersion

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
    }
    return DocumentVersion.objects.create(document=document, **(fields | overrides))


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
