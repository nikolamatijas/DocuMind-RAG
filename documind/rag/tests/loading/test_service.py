"""The database is real. Reading and the embedding model are replaced."""

import datetime
from dataclasses import replace

import pytest
from django.db import DataError

from documind.documents.enums import DateSource
from documind.documents.models import EMBEDDING_DIMENSIONS, Chunk, Document, DocumentVersion
from documind.rag.chunking.service import DocumentChunker
from documind.rag.embeddings.errors import EmbeddingError
from documind.rag.embeddings.interfaces import Vector
from documind.rag.embeddings.service import ChunkEmbedder
from documind.rag.loading.processing_settings import ProcessingSettings
from documind.rag.loading.service import DocumentLoader, LoadOutcome, SourceDocument
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.page import Page, TextLine
from documind.rag.reading.service import DocumentReader

pytestmark = pytest.mark.django_db

PROCESSING = ProcessingSettings(
    max_text_tokens=450,
    max_header_tokens=50,
    embedding_model="example-model",
    reading_tool="example-reader 1.0",
    code_hash="abc",
)
SOURCE = SourceDocument(
    name="Library rules",
    file_name="rules.pdf",
    content=b"Books are returned within 21 days.",
    document_date=datetime.date(2025, 1, 1),
    date_source=DateSource.MANUAL,
)


class FakeParser:
    """Returns one page for each line of the content, with a heading above the text."""

    def __init__(self) -> None:
        self.calls = 0

    def parse(self, content: bytes) -> list[Page]:
        self.calls += 1
        return [
            Page(
                number=number,
                blocks=(TextLine(f"Rule {number}", 60, heading_level=1), TextLine(line, 80)),
                broken_character_share=0.0,
            )
            for number, line in enumerate(content.decode().splitlines(), start=1)
        ]


class FakeModel:
    def __init__(self, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        self.dimensions = dimensions

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        return [[0.5] * self.dimensions for _ in texts]


class BrokenModel:
    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        raise EmbeddingError("The model cannot be reached.")


def make_loader(
    parser: FakeParser | None = None,
    model: FakeModel | BrokenModel | None = None,
    processing: ProcessingSettings = PROCESSING,
) -> DocumentLoader:
    return DocumentLoader(
        reader=DocumentReader(parser or FakeParser()),
        chunker=DocumentChunker(count_tokens=lambda text: len(text.split())),
        embedder=ChunkEmbedder(model or FakeModel()),
        processing=processing,
    )


def saved_texts(version: DocumentVersion) -> list[str]:
    return list(version.chunks.order_by("position").values_list("text", flat=True))


def test_new_document_is_saved_with_its_chunks() -> None:
    source = replace(SOURCE, content=b"Books: 21 days.\nMagazines: 7 days.")

    result = make_loader().load(source)

    assert (result.outcome, result.chunk_count) == (LoadOutcome.NEW_DOCUMENT, 2)
    version = DocumentVersion.objects.get()
    assert (version.document.title, version.number, version.is_active) == ("Library rules", 1, True)
    assert (version.file_name, version.document_date) == ("rules.pdf", datetime.date(2025, 1, 1))
    assert version.processing_settings == PROCESSING.describe("Library rules")
    second = version.chunks.get(position=2)
    assert (second.text, second.header) == ("Magazines: 7 days.", "Library rules › Rule 2")
    assert (second.heading_path, second.page_start, second.page_end) == (["Rule 2"], 2, 2)
    assert second.embedding_model == "example-model"
    assert len(second.embedding) == EMBEDDING_DIMENSIONS


def test_second_load_changes_nothing_and_does_not_read_the_document() -> None:
    parser = FakeParser()
    loader = make_loader(parser)
    loader.load(SOURCE)
    chunk_ids = list(Chunk.objects.values_list("pk", flat=True))

    result = loader.load(SOURCE)

    assert result.outcome == LoadOutcome.SKIPPED
    assert parser.calls == 1
    assert DocumentVersion.objects.count() == 1
    assert list(Chunk.objects.values_list("pk", flat=True)) == chunk_ids


def test_changed_settings_replace_the_chunks_of_the_same_version() -> None:
    make_loader().load(SOURCE)
    old_chunk = Chunk.objects.get()
    changed = replace(PROCESSING, embedding_model="other-model")

    result = make_loader(processing=changed).load(SOURCE)

    assert result.outcome == LoadOutcome.PROCESSED_AGAIN
    version = DocumentVersion.objects.get()
    assert version.processing_settings == changed.describe("Library rules")
    new_chunk = Chunk.objects.get()
    assert new_chunk.pk != old_chunk.pk
    assert new_chunk.embedding_model == "other-model"


def test_new_content_becomes_the_active_version_and_the_old_one_keeps_its_chunks() -> None:
    make_loader().load(SOURCE)

    result = make_loader().load(replace(SOURCE, content=b"Books are returned within 30 days."))

    assert result.outcome == LoadOutcome.NEW_VERSION
    old, new = DocumentVersion.objects.order_by("number")
    assert Document.objects.count() == 1
    assert [(old.number, old.is_active), (new.number, new.is_active)] == [(1, False), (2, True)]
    assert saved_texts(old) == ["Books are returned within 21 days."]
    assert saved_texts(new) == ["Books are returned within 30 days."]


def test_same_content_under_another_name_is_another_document() -> None:
    make_loader().load(SOURCE)

    result = make_loader().load(replace(SOURCE, name="Rules of the library"))

    assert result.outcome == LoadOutcome.NEW_DOCUMENT
    assert Document.objects.count() == 2


def test_failed_embedding_saves_nothing() -> None:
    with pytest.raises(EmbeddingError):
        make_loader(model=BrokenModel()).load(SOURCE)

    assert not Document.objects.exists()


@pytest.mark.parametrize(
    ("model", "error"),
    [(BrokenModel(), EmbeddingError), (FakeModel(dimensions=3), DataError)],
    ids=["before saving", "while saving"],
)
def test_failure_keeps_what_was_saved_before(
    model: FakeModel | BrokenModel, error: type[Exception]
) -> None:
    make_loader().load(SOURCE)
    chunk = Chunk.objects.get()
    changed = replace(PROCESSING, code_hash="changed")

    with pytest.raises(error):
        make_loader(model=model, processing=changed).load(SOURCE)

    assert Chunk.objects.get().pk == chunk.pk
    version = DocumentVersion.objects.get()
    assert version.processing_settings == PROCESSING.describe("Library rules")


def test_document_without_text_is_an_error() -> None:
    with pytest.raises(DocumentReadError, match="no text"):
        make_loader().load(replace(SOURCE, content=b""))

    assert not Document.objects.exists()
