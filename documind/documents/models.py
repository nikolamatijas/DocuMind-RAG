"""Documents, their versions and the chunks that search finds."""

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q
from pgvector.django import VectorField

from documind.documents.enums import DateSource

# The size of the vector column. An embedding model with another size needs a migration.
EMBEDDING_DIMENSIONS = 1024


class Document(models.Model):
    """A business document, independent of how many times its content changed."""

    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title


class DocumentVersion(models.Model):
    """One concrete file of a document. Search only ever uses the active version."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField()
    file_name = models.CharField(max_length=255)
    checksum_sha256 = models.CharField(max_length=64)
    document_date = models.DateField()
    date_source = models.CharField(max_length=20, choices=DateSource)
    is_active = models.BooleanField(default=False)
    # Everything that decided what the chunks look like. When it differs from the current
    # settings, the version has to be processed again.
    processing_settings = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["document", "number"], name="document_version_unique_number"
            ),
            models.UniqueConstraint(
                fields=["document"],
                condition=Q(is_active=True),
                name="document_version_single_active",
            ),
            models.CheckConstraint(
                condition=Q(number__gte=1), name="document_version_number_positive"
            ),
            models.CheckConstraint(
                condition=Q(checksum_sha256__regex=r"^[0-9a-f]{64}$"),
                name="document_version_checksum_format",
            ),
            models.CheckConstraint(
                condition=Q(date_source__in=DateSource.values),
                name="document_version_date_source_valid",
            ),
        )

    def __str__(self) -> str:
        return f"{self.document_id} v{self.number}"


class Chunk(models.Model):
    """A piece of one document version, with the vector that search compares."""

    document_version = models.ForeignKey(
        DocumentVersion, on_delete=models.CASCADE, related_name="chunks"
    )
    position = models.PositiveIntegerField()
    text = models.TextField()
    # The context that was in front of the text when the vector was made, never part of a citation.
    header = models.TextField()
    # From the widest heading to the closest one, empty for text before the first heading.
    heading_path = ArrayField(models.TextField(), blank=True)
    page_start = models.PositiveIntegerField()
    page_end = models.PositiveIntegerField()
    embedding = VectorField(dimensions=EMBEDDING_DIMENSIONS)
    embedding_model = models.CharField(max_length=100)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["document_version", "position"], name="chunk_unique_position"
            ),
            models.CheckConstraint(condition=Q(position__gte=1), name="chunk_position_positive"),
            models.CheckConstraint(
                condition=Q(page_start__gte=1, page_end__gte=F("page_start")),
                name="chunk_page_range_valid",
            ),
            models.CheckConstraint(condition=~Q(text=""), name="chunk_text_not_empty"),
            models.CheckConstraint(
                condition=~Q(embedding_model=""), name="chunk_embedding_model_not_empty"
            ),
        )

    def __str__(self) -> str:
        return f"{self.document_version_id} #{self.position}"
