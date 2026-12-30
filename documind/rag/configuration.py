"""The one place that chooses tools and reads their settings."""

from django.conf import settings

from documind.rag.chunking.adapters.huggingface.token_counter import TokenCounter
from documind.rag.chunking.service import DocumentChunker
from documind.rag.embeddings.adapters.ollama.embedding_model import OllamaEmbeddingModel
from documind.rag.embeddings.service import ChunkEmbedder
from documind.rag.loading.processing_settings import (
    PROCESSING_CODE,
    ProcessingSettings,
    hash_code,
)
from documind.rag.loading.service import DocumentLoader
from documind.rag.reading.adapters.docling.parser import DoclingParser
from documind.rag.reading.service import DocumentReader
from documind.rag.retrieval.service import SemanticSearch


def build_document_reader() -> DocumentReader:
    return DocumentReader(parser=DoclingParser(settings.DOCLING_BASE_URL))


def build_document_chunker() -> DocumentChunker:
    """Load the tokenizer from a file, so build it once and use it for many documents."""
    return DocumentChunker(count_tokens=TokenCounter(settings.EMBEDDING_TOKENIZER_PATH).count)


def build_chunk_embedder() -> ChunkEmbedder:
    return ChunkEmbedder(_build_embedding_model())


def build_semantic_search() -> SemanticSearch:
    return SemanticSearch(_build_embedding_model(), settings.EMBEDDING_MODEL)


def _build_embedding_model() -> OllamaEmbeddingModel:
    """One function, so that questions and chunks always get vectors from the same model."""
    return OllamaEmbeddingModel(settings.OLLAMA_BASE_URL, settings.EMBEDDING_MODEL)


def build_document_loader() -> DocumentLoader:
    """Ask Docling for its version, so raise DocumentReadError when it does not answer."""
    parser = DoclingParser(settings.DOCLING_BASE_URL)
    chunker = build_document_chunker()
    return DocumentLoader(
        reader=DocumentReader(parser),
        chunker=chunker,
        embedder=build_chunk_embedder(),
        processing=ProcessingSettings(
            max_text_tokens=chunker.limits.max_text_tokens,
            max_header_tokens=chunker.limits.max_header_tokens,
            embedding_model=settings.EMBEDDING_MODEL,
            reading_tool=parser.tool_version(),
            code_hash=hash_code(PROCESSING_CODE),
        ),
    )
