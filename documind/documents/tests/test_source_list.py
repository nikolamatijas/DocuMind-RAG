import datetime
from pathlib import Path

import pytest

from documind.documents.source_list import ListedDocument, SourceListError, read_source_list

FIRST = "{file: travel.pdf, name: Travel rules, date: 2025-01-31}"


@pytest.fixture
def directory(tmp_path: Path) -> Path:
    for file_name in ("travel.pdf", "leave.pdf"):
        (tmp_path / file_name).write_bytes(b"%PDF")
    return tmp_path


def write_list(directory: Path, *entries: str) -> None:
    lines = ["documents:", *(f"  - {entry}" for entry in entries)]
    (directory / "metadata.yaml").write_text("\n".join(lines), encoding="utf-8")


def test_documents_are_returned_in_the_order_of_the_list(directory: Path) -> None:
    write_list(directory, FIRST, "{file: leave.pdf, name: Pravilnik o šihti, date: 2024-02-29}")

    assert read_source_list(directory) == [
        ListedDocument(directory / "travel.pdf", "Travel rules", datetime.date(2025, 1, 31)),
        ListedDocument(directory / "leave.pdf", "Pravilnik o šihti", datetime.date(2024, 2, 29)),
    ]


def test_file_that_is_not_on_the_list_is_left_out(directory: Path) -> None:
    write_list(directory, FIRST)

    assert [document.path.name for document in read_source_list(directory)] == ["travel.pdf"]


@pytest.mark.parametrize(
    ("second", "message"),
    [
        ("{file: leave.pdf, name: Leave rules}", "exactly these fields"),
        ("{file: leave.pdf, name: Leave rules, date: 2025-01-31, x: 1}", "exactly these fields"),
        ("leave.pdf", "exactly these fields"),
        ("{file: leave.pdf, name: ' ', date: 2025-01-31}", "'name' must be a text"),
        ("{file: leave.pdf, name: [Leave], date: 2025-01-31}", "'name' must be a text"),
        (
            "{file: missing.pdf, name: Leave rules, date: 2025-01-31}",
            "'missing.pdf' does not",
        ),
        ("{file: leave.pdf, name: Leave rules, date: 2025-02-30}", "'2025-02-30' is not a date"),
        ("{file: leave.pdf, name: Leave rules, date: 31.01.2025}", "'31.01.2025' is not a date"),
        (
            "{file: leave.pdf, name: Travel rules, date: 2025-01-31}",
            "'Travel rules' is already",
        ),
        ("{file: travel.pdf, name: Leave rules, date: 2025-01-31}", "'travel.pdf' is already"),
    ],
)
def test_mistake_is_reported_with_the_position_of_the_document(
    directory: Path, second: str, message: str
) -> None:
    write_list(directory, FIRST, second)

    with pytest.raises(SourceListError, match=f"document 2: .*{message}"):
        read_source_list(directory)


@pytest.mark.parametrize("content", ["", "documents:", "documents: []", "- travel.pdf"])
def test_list_without_documents_is_a_mistake(directory: Path, content: str) -> None:
    (directory / "metadata.yaml").write_text(content, encoding="utf-8")

    with pytest.raises(SourceListError, match="has no list of documents"):
        read_source_list(directory)


def test_list_that_is_not_yaml_is_a_mistake(directory: Path) -> None:
    (directory / "metadata.yaml").write_text("documents: [", encoding="utf-8")

    with pytest.raises(SourceListError, match="cannot be read"):
        read_source_list(directory)


def test_missing_list_is_a_mistake(directory: Path) -> None:
    with pytest.raises(SourceListError, match="cannot be read"):
        read_source_list(directory)
