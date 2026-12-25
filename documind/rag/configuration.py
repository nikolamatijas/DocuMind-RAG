"""The one place that chooses tools and reads their settings."""

from django.conf import settings

from documind.rag.reading.adapters.docling.parser import DoclingParser
from documind.rag.reading.service import DocumentReader


def build_document_reader() -> DocumentReader:
    return DocumentReader(parser=DoclingParser(settings.DOCLING_BASE_URL))
