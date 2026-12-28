"""The one place that chooses tools and reads their settings."""

from django.conf import settings

from documind.rag.chunking.adapters.huggingface.token_counter import TokenCounter
from documind.rag.chunking.service import DocumentChunker
from documind.rag.reading.adapters.docling.parser import DoclingParser
from documind.rag.reading.service import DocumentReader


def build_document_reader() -> DocumentReader:
    return DocumentReader(parser=DoclingParser(settings.DOCLING_BASE_URL))


def build_document_chunker() -> DocumentChunker:
    """Load the tokenizer from a file, so build it once and use it for many documents."""
    return DocumentChunker(count_tokens=TokenCounter(settings.EMBEDDING_TOKENIZER_PATH).count)
