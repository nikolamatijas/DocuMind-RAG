"""The database and search are real. Only the embedding model is replaced."""

import datetime
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from documind.documents.enums import DateSource
from documind.documents.models import EMBEDDING_DIMENSIONS, Chunk, Document, DocumentVersion
from documind.evaluation.management.commands import evaluate
from documind.rag.embeddings.errors import EmbeddingError
from documind.rag.embeddings.interfaces import Vector
from documind.rag.retrieval.service import SemanticSearch

pytestmark = pytest.mark.django_db

QUESTIONS = """
- id: q01
  category: regular
  question: borrowing
  sources:
    - {file: library.pdf, page: 1, quote: Text number 1.}
- id: q02
  category: identifier
  question: borrowing
  sources:
    - {file: library.pdf, page: 2, quote: Text number 2.}
    - {file: library.pdf, page: 7, quote: Text number 7.}
- id: q03
  category: identifier
  question: borrowing
  sources:
    - {file: library.pdf, page: 30, quote: Text number 30.}
- id: q04
  category: unanswerable
  question: weather
  sources: []
"""


def make_vector(distance: int) -> Vector:
    """Return a vector that is further from the question when the number is higher."""
    return [1.0, distance / 10] + [0.0] * (EMBEDDING_DIMENSIONS - 2)


class FakeModel:
    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        return [make_vector(0) for _ in texts]


class BrokenModel:
    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        raise EmbeddingError("The model cannot be reached.")


@pytest.fixture
def questions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    use_model(monkeypatch, FakeModel())
    path = tmp_path / "questions.yaml"
    path.write_text(QUESTIONS, encoding="utf-8")
    return path


@pytest.fixture
def chunks() -> None:
    """Save 30 chunks. The one that search puts on place N is on page N."""
    version = DocumentVersion.objects.create(
        document=Document.objects.create(title="Library rules"),
        number=1,
        file_name="library.pdf",
        checksum_sha256="a" * 64,
        document_date=datetime.date(2025, 1, 1),
        date_source=DateSource.MANUAL,
        is_active=True,
        processing_settings={"document_name": "Library rules", "max_text_tokens": 450},
    )
    Chunk.objects.bulk_create(
        Chunk(
            document_version=version,
            position=place,
            text=f"Text number {place}.",
            header="",
            heading_path=[],
            page_start=place,
            page_end=place,
            embedding=make_vector(place),
            embedding_model="example-model",
        )
        for place in range(1, 31)
    )


def use_model(monkeypatch: pytest.MonkeyPatch, model: FakeModel | BrokenModel) -> None:
    search = SemanticSearch(model, "example-model")
    monkeypatch.setattr(evaluate, "build_semantic_search", lambda: search)


@pytest.mark.usefixtures("chunks")
def test_report_shows_data_averages_and_missed_sources(questions: Path) -> None:
    output = StringIO()

    call_command("evaluate", str(questions), stdout=output)

    # q01: place 1. q02: places 2 and 7. q03: place 30, which is too far.
    assert output.getvalue().splitlines() == [
        "Search: semantic",
        "Data: 1 documents, 30 chunks",
        "Processing: max_text_tokens=450",
        "",
        "             questions  Recall@5  Recall@20    MRR  page@5",
        "all                  3       50%        67%   0.50     50%",
        "regular              1      100%       100%   1.00    100%",
        "identifier           2       25%        50%   0.25     25%",
        "Questions without an answer, not measured: 1",
        "",
        "Sources that are not among the first 5:",
        "q02 source 2: place 7 (right page: place 7)",
        "q03 source 1: not in the first 20 (right page: not in the first 20)",
    ]


@pytest.mark.usefixtures("chunks")
def test_failed_search_is_an_error_and_not_a_bad_result(
    questions: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_model(monkeypatch, BrokenModel())

    with pytest.raises(CommandError, match="cannot be reached"):
        call_command("evaluate", str(questions))


def test_empty_database_is_an_error_and_not_a_bad_result(questions: Path) -> None:
    with pytest.raises(CommandError, match="Run ingest first"):
        call_command("evaluate", str(questions))


@pytest.mark.usefixtures("chunks")
def test_mistake_in_the_questions_stops_the_command(questions: Path) -> None:
    questions.write_text("- id: q01", encoding="utf-8")

    with pytest.raises(CommandError, match="Question 1: the field 'category' is missing"):
        call_command("evaluate", str(questions))
