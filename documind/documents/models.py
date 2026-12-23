"""Documents and their versions."""

from django.db import models
from django.db.models import Q


class Document(models.Model):
    """A business document, independent of how many times its content changed."""

    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title


class DocumentVersion(models.Model):
    """One concrete file of a document. Search only ever uses the active version."""

    class DateSource(models.TextChoices):
        """Where document_date came from, which tells how far it can be trusted."""

        MANUAL = "manual"
        FILE_METADATA = "file_metadata"
        SOURCE_SYSTEM = "source_system"
        UPLOAD = "upload"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField()
    file_name = models.CharField(max_length=255)
    checksum_sha256 = models.CharField(max_length=64)
    document_date = models.DateField()
    date_source = models.CharField(max_length=20, choices=DateSource)
    is_active = models.BooleanField(default=False)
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
                condition=Q(date_source__in=["manual", "file_metadata", "source_system", "upload"]),
                name="document_version_date_source_valid",
            ),
        )

    def __str__(self) -> str:
        return f"{self.document_id} v{self.number}"
