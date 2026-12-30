from pathlib import Path

import pytest

from documind.rag.loading.processing_settings import (
    PROCESSING_CODE,
    ProcessingSettings,
    hash_code,
)


@pytest.fixture
def code(tmp_path: Path) -> Path:
    directory = tmp_path / "chunking"
    directory.mkdir()
    (directory / "rules.py").write_bytes(b"LIMIT = 1\nSHARE = 2\n")
    return directory


def test_hash_changes_with_the_code(code: Path) -> None:
    before = hash_code([code])

    (code / "rules.py").write_bytes(b"LIMIT = 1\nSHARE = 3\n")

    assert hash_code([code]) != before


def test_hash_changes_with_a_new_file(code: Path) -> None:
    before = hash_code([code])

    (code / "more_rules.py").write_bytes(b"")

    assert hash_code([code]) != before


def test_hash_does_not_depend_on_line_ends_or_other_files(code: Path) -> None:
    before = hash_code([code])

    (code / "rules.py").write_bytes(b"LIMIT = 1\r\nSHARE = 2\r\n")
    (code / "rules.cpython-314.pyc").write_bytes(b"compiled")

    assert hash_code([code]) == before


def test_code_of_every_processing_step_is_found() -> None:
    assert [directory.name for directory in PROCESSING_CODE] == [
        "reading",
        "chunking",
        "embeddings",
    ]
    assert all((directory / "service.py").is_file() for directory in PROCESSING_CODE)


def test_description_has_the_document_name_and_all_settings() -> None:
    processing = ProcessingSettings(
        max_text_tokens=450,
        max_header_tokens=50,
        embedding_model="example-model",
        reading_tool="example-reader 1.0",
        code_hash="abc",
    )

    assert processing.describe("Library rules") == {
        "document_name": "Library rules",
        "max_text_tokens": 450,
        "max_header_tokens": 50,
        "embedding_model": "example-model",
        "reading_tool": "example-reader 1.0",
        "code_hash": "abc",
    }
