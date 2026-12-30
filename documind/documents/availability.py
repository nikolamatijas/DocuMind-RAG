"""The one place that decides which documents may be searched."""

from django.db.models import QuerySet

from documind.documents.models import Document


def available_documents() -> QuerySet[Document]:
    """Return all documents, because there are no users and access rights yet."""
    return Document.objects.all()
