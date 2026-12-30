"""Loads one document: reads it, makes its chunks and vectors, and saves them."""

import hashlib
import logging
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from django.db import transaction

from documind.documents.enums import DateSource
from documind.documents.models import Chunk, Document, DocumentVersion
from documind.rag.chunking.service import DocumentChunker, TextChunk
from documind.rag.embeddings.interfaces import Vector
from documind.rag.embeddings.service import ChunkEmbedder
from documind.rag.loading.processing_settings import ProcessingSettings
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.service import DocumentReader, SuspiciousPage

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceDocument:
    """A file with what is known about it. The name decides which document it belongs to."""

    name: str
    file_name: str
    content: bytes
    document_date: date
    date_source: DateSource


class LoadOutcome(StrEnum):
    SKIPPED = "skipped"
    PROCESSED_AGAIN = "processed again"
    NEW_VERSION = "new version"
    NEW_DOCUMENT = "new document"


@dataclass(frozen=True)
class LoadResult:
    """What was done. A skipped document was not read, so it has no chunks or pages here."""

    outcome: LoadOutcome
    chunk_count: int = 0
    suspicious_pages: tuple[SuspiciousPage, ...] = ()


@dataclass(frozen=True)
class DocumentLoader:
    """Loads documents, and skips those that would give the same chunks as before."""

    reader: DocumentReader
    chunker: DocumentChunker
    embedder: ChunkEmbedder
    processing: ProcessingSettings

    def load(self, source: SourceDocument) -> LoadResult:
        """Save the document whole or not at all.

        Raise DocumentReadError or EmbeddingError if it cannot be processed. What was saved
        before then stays as it was.
        """
        checksum = hashlib.sha256(source.content).hexdigest()
        description = self.processing.describe(source.name)
        active = DocumentVersion.objects.filter(document__title=source.name, is_active=True).first()
        same_content = active is not None and active.checksum_sha256 == checksum
        if same_content and active.processing_settings == description:
            return LoadResult(LoadOutcome.SKIPPED)

        # Slow work and network calls, so they stay outside of the transaction.
        content = self.reader.read(source.content)
        chunks = self.chunker.split(content.pages, source.name)
        if not chunks:
            raise DocumentReadError("The document has no text.")
        vectors = self.embedder.embed(chunks)

        with transaction.atomic():
            if same_content:
                outcome, version = LoadOutcome.PROCESSED_AGAIN, active
                version.chunks.all().delete()
                version.processing_settings = description
                version.save(update_fields=["processing_settings"])
            else:
                outcome = LoadOutcome.NEW_VERSION if active else LoadOutcome.NEW_DOCUMENT
                version = _create_version(source, checksum, description, active)
            self._save_chunks(version, chunks, vectors)

        logger.info("Loaded version=%d chunks=%d outcome=%s", version.pk, len(chunks), outcome)
        return LoadResult(outcome, len(chunks), tuple(content.suspicious_pages))

    def _save_chunks(
        self, version: DocumentVersion, chunks: list[TextChunk], vectors: list[Vector]
    ) -> None:
        Chunk.objects.bulk_create(
            Chunk(
                document_version=version,
                position=position,
                text=chunk.text,
                header=chunk.header,
                heading_path=list(chunk.heading_path),
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                embedding=vector,
                embedding_model=self.processing.embedding_model,
            )
            for position, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True), start=1)
        )


def _create_version(
    source: SourceDocument,
    checksum: str,
    description: dict[str, str | int],
    previous: DocumentVersion | None,
) -> DocumentVersion:
    """Create the next version and make it the active one. The previous one keeps its chunks."""
    if previous is None:
        document, number = Document.objects.create(title=source.name), 1
    else:
        document, number = previous.document, previous.number + 1
        # First, because the database allows only one active version.
        previous.is_active = False
        previous.save(update_fields=["is_active"])
    return DocumentVersion.objects.create(
        document=document,
        number=number,
        file_name=source.file_name,
        checksum_sha256=checksum,
        document_date=source.document_date,
        date_source=source.date_source,
        is_active=True,
        processing_settings=description,
    )
