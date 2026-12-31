from pathlib import Path

import pytest

from documind.evaluation.questions import (
    Category,
    ExpectedSource,
    Question,
    QuestionsError,
    read_questions,
)

REGULAR = """
- id: q01
  category: regular
  question: How long can a book be borrowed?
  expected_answer: 21 days.
  sources:
    - {file: library.pdf, page: 2, quote: Books are returned within 21 days.}
"""
UNANSWERABLE = """
- id: q02
  category: unanswerable
  question: Who wrote the rules?
  sources: []
"""


def write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "questions.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_questions_are_read_with_their_sources(tmp_path: Path) -> None:
    assert read_questions(write(tmp_path, REGULAR + UNANSWERABLE)) == [
        Question(
            question_id="q01",
            category=Category.REGULAR,
            text="How long can a book be borrowed?",
            sources=(ExpectedSource("library.pdf", 2, "Books are returned within 21 days."),),
        ),
        Question("q02", Category.UNANSWERABLE, "Who wrote the rules?", sources=()),
    ]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("  category: regular\n", "", "Question 1: the field 'category' is missing"),
        ("category: regular", "category: other", "Question 1: 'other' is not a valid Category"),
        ("category: regular", "category: unanswerable", "Question 1: only a question without"),
        ("page: 2", "page: 0", "Question 1: 0 is not a page number"),
        ("page: 2", "page: two", "Question 1: 'two' is not a page number"),
        ("Books are returned within 21 days.", "''", "Question 1: the field 'quote' must be"),
        ("id: q01", "id: q02", "Question 2: q02 is repeated"),
    ],
)
def test_mistake_is_reported_with_the_position_of_the_question(
    tmp_path: Path, old: str, new: str, message: str
) -> None:
    path = write(tmp_path, REGULAR.replace(old, new) + UNANSWERABLE)

    with pytest.raises(QuestionsError, match=message):
        read_questions(path)


def test_question_with_an_answer_must_have_a_source(tmp_path: Path) -> None:
    path = write(tmp_path, UNANSWERABLE.replace("unanswerable", "regular"))

    with pytest.raises(QuestionsError, match="Question 1: only a question without an answer"):
        read_questions(path)


@pytest.mark.parametrize("content", ["", "questions: 1", "- ["])
def test_file_without_a_list_of_questions_is_a_mistake(tmp_path: Path, content: str) -> None:
    with pytest.raises(QuestionsError, match=r"questions\.yaml"):
        read_questions(write(tmp_path, content))


def test_missing_file_is_a_mistake(tmp_path: Path) -> None:
    with pytest.raises(QuestionsError, match="cannot be read"):
        read_questions(tmp_path / "questions.yaml")
