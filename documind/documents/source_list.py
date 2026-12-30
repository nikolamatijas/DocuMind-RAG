"""Reads the list of documents that the ingest command is allowed to load."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

LIST_FILE_NAME = "metadata.yaml"
_FIELDS = {"file", "name", "date"}


class SourceListError(Exception):
    """The list has a mistake that a person has to correct."""


@dataclass(frozen=True)
class ListedDocument:
    """One PDF from the list, with what a person confirmed about it."""

    path: Path
    name: str
    document_date: date


def read_source_list(directory: Path) -> list[ListedDocument]:
    """Return the documents from the list in the directory, in the same order.

    Raise SourceListError on the first mistake, so that nothing is loaded from a wrong list.
    """
    try:
        text = (directory / LIST_FILE_NAME).read_text(encoding="utf-8")
        # This loader makes only text, lists and mappings, so it is as safe as SafeLoader. It
        # leaves dates as text, and a wrong one can be reported together with its document.
        content = yaml.load(text, Loader=yaml.BaseLoader)  # noqa: S506
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise SourceListError(f"{LIST_FILE_NAME} cannot be read: {error}") from error

    entries = content.get("documents") if isinstance(content, dict) else None
    if not isinstance(entries, list) or not entries:
        raise SourceListError(f"{LIST_FILE_NAME} has no list of documents.")

    documents: list[ListedDocument] = []
    for position, entry in enumerate(entries, start=1):
        try:
            document = _read_entry(entry, directory)
            _check_not_repeated(document, documents)
        except ValueError as error:
            raise SourceListError(f"{LIST_FILE_NAME}, document {position}: {error}") from error
        documents.append(document)
    return documents


def _read_entry(entry: object, directory: Path) -> ListedDocument:
    if not isinstance(entry, dict) or set(entry) != _FIELDS:
        raise ValueError("it must have exactly these fields: file, name, date.")
    for field, value in entry.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"the field '{field}' must be a text that is not empty.")

    path = directory / entry["file"]
    if not path.is_file():
        raise ValueError(f"the file '{entry['file']}' does not exist.")
    try:
        document_date = date.fromisoformat(entry["date"])
    except ValueError as error:
        raise ValueError(f"'{entry['date']}' is not a date such as 2025-01-31.") from error
    return ListedDocument(path, entry["name"].strip(), document_date)


def _check_not_repeated(document: ListedDocument, previous: list[ListedDocument]) -> None:
    # The name decides which document a PDF belongs to, so the second PDF would replace the first.
    if any(document.name == other.name for other in previous):
        raise ValueError(f"the name '{document.name}' is already on the list.")
    # The same PDF under two names would be in the search twice.
    if any(document.path == other.path for other in previous):
        raise ValueError(f"the file '{document.path.name}' is already on the list.")
