"""The loader is replaced. Its own tests check what is saved in the database."""

import datetime
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from documind.documents.enums import DateSource
from documind.documents.management.commands import ingest
from documind.rag.loading.service import LoadOutcome, LoadResult, SourceDocument
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.postprocessing.page_warnings import PageWarning
from documind.rag.reading.service import SuspiciousPage


class FakeLoader:
    """Gives the prepared answers in order. An answer that is an error is raised."""

    def __init__(self, *answers: LoadResult | Exception) -> None:
        self.answers = list(answers)
        self.sources: list[SourceDocument] = []

    def load(self, source: SourceDocument) -> LoadResult:
        self.sources.append(source)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def directory(tmp_path: Path) -> Path:
    (tmp_path / "travel.pdf").write_bytes(b"travel content")
    (tmp_path / "leave.pdf").write_bytes(b"leave content")
    (tmp_path / "metadata.yaml").write_text(
        "documents:\n"
        "  - {file: travel.pdf, name: Travel rules, date: 2025-01-31}\n"
        "  - {file: leave.pdf, name: Leave rules, date: 2024-02-29}\n",
        encoding="utf-8",
    )
    return tmp_path


def use_loader(monkeypatch: pytest.MonkeyPatch, loader: FakeLoader) -> None:
    monkeypatch.setattr(ingest, "build_document_loader", lambda: loader)


def test_listed_documents_are_loaded_with_their_metadata(
    monkeypatch: pytest.MonkeyPatch, directory: Path
) -> None:
    loader = FakeLoader(LoadResult(LoadOutcome.NEW_DOCUMENT), LoadResult(LoadOutcome.NEW_DOCUMENT))
    use_loader(monkeypatch, loader)

    call_command("ingest", str(directory), stdout=StringIO())

    assert loader.sources == [
        SourceDocument(
            name="Travel rules",
            file_name="travel.pdf",
            content=b"travel content",
            document_date=datetime.date(2025, 1, 31),
            date_source=DateSource.MANUAL,
        ),
        SourceDocument(
            name="Leave rules",
            file_name="leave.pdf",
            content=b"leave content",
            document_date=datetime.date(2024, 2, 29),
            date_source=DateSource.MANUAL,
        ),
    ]


def test_result_of_each_document_is_shown(monkeypatch: pytest.MonkeyPatch, directory: Path) -> None:
    pages = (SuspiciousPage(7, PageWarning.NOTHING_FOUND),)
    use_loader(
        monkeypatch,
        FakeLoader(
            LoadResult(LoadOutcome.NEW_VERSION, chunk_count=42, suspicious_pages=pages),
            LoadResult(LoadOutcome.SKIPPED),
        ),
    )
    output = StringIO()

    call_command("ingest", str(directory), stdout=output)

    assert output.getvalue().splitlines() == [
        "1/2 Travel rules: new version, 42 chunks, look at page 7 (nothing_found)",
        "2/2 Leave rules: skipped",
        "Loaded: 1, skipped: 1, failed: 0",
    ]


@pytest.mark.parametrize("error", [DocumentReadError("No text."), RuntimeError("Unexpected.")])
def test_failed_document_does_not_stop_the_others_but_the_command_fails(
    monkeypatch: pytest.MonkeyPatch, directory: Path, error: Exception
) -> None:
    use_loader(monkeypatch, FakeLoader(error, LoadResult(LoadOutcome.NEW_DOCUMENT, chunk_count=18)))
    output = StringIO()

    # CommandError is what makes the exit code different from zero.
    with pytest.raises(CommandError, match=r"not loaded: Travel rules$"):
        call_command("ingest", str(directory), stdout=output)

    assert output.getvalue().splitlines() == [
        f"1/2 Travel rules: FAILED, {error}",
        "2/2 Leave rules: new document, 18 chunks",
        "Loaded: 1, skipped: 0, failed: 1",
    ]


def test_mistake_in_the_list_stops_the_command_before_any_document(
    monkeypatch: pytest.MonkeyPatch, directory: Path
) -> None:
    loader = FakeLoader()
    use_loader(monkeypatch, loader)
    (directory / "leave.pdf").unlink()

    with pytest.raises(CommandError, match=r"document 2: the file 'leave\.pdf' does not"):
        call_command("ingest", str(directory))

    assert loader.sources == []


def test_unavailable_reading_tool_stops_the_command(
    monkeypatch: pytest.MonkeyPatch, directory: Path
) -> None:
    def build() -> FakeLoader:
        raise DocumentReadError("Docling cannot be reached.")

    monkeypatch.setattr(ingest, "build_document_loader", build)

    with pytest.raises(CommandError, match=r"Docling cannot be reached\."):
        call_command("ingest", str(directory))
