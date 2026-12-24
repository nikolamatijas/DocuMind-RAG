"""Fixed sets of values used by the document models."""

from django.db import models


class DateSource(models.TextChoices):
    """Where a document date came from, which tells how far it can be trusted."""

    MANUAL = "manual"
    FILE_METADATA = "file_metadata"
    SOURCE_SYSTEM = "source_system"
    UPLOAD = "upload"
