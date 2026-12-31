"""Reads the questions with which search is measured."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import yaml


class QuestionsError(Exception):
    """The file with questions has a mistake that a person has to correct."""


class Category(StrEnum):
    REGULAR = "regular"
    IDENTIFIER = "identifier"
    # The documents have no answer, so there is nothing that search should find.
    UNANSWERABLE = "unanswerable"


@dataclass(frozen=True)
class ExpectedSource:
    """A place with the answer. The quote is the sentence that answers the question."""

    file_name: str
    page: int
    quote: str


@dataclass(frozen=True)
class Question:
    question_id: str
    category: Category
    text: str
    sources: tuple[ExpectedSource, ...]


def read_questions(path: Path) -> list[Question]:
    """Return the questions in the order of the file. Raise QuestionsError on the first mistake."""
    try:
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise QuestionsError(f"{path.name} cannot be read: {error}") from error
    if not isinstance(entries, list) or not entries:
        raise QuestionsError(f"{path.name} has no list of questions.")

    questions: list[Question] = []
    for position, entry in enumerate(entries, start=1):
        try:
            question = _read_question(entry)
        except KeyError as error:
            raise QuestionsError(f"Question {position}: the field {error} is missing.") from error
        except (TypeError, ValueError) as error:
            raise QuestionsError(f"Question {position}: {error}") from error
        if any(question.question_id == other.question_id for other in questions):
            raise QuestionsError(f"Question {position}: {question.question_id} is repeated.")
        questions.append(question)
    return questions


def _read_question(entry: dict[str, object]) -> Question:
    category = Category(entry["category"])
    sources = tuple(_read_source(source) for source in entry["sources"])
    if (category == Category.UNANSWERABLE) == bool(sources):
        raise ValueError("only a question without an answer has no sources.")
    return Question(_text(entry, "id"), category, _text(entry, "question"), sources)


def _read_source(source: dict[str, object]) -> ExpectedSource:
    page = source["page"]
    if not isinstance(page, int) or page < 1:
        raise ValueError(f"{page!r} is not a page number.")
    return ExpectedSource(_text(source, "file"), page, _text(source, "quote"))


def _text(entry: dict[str, object], field: str) -> str:
    value = entry[field]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"the field '{field}' must be a text that is not empty.")
    return value
