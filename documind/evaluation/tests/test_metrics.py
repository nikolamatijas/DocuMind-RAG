import pytest

from documind.evaluation.metrics import QuestionResult, Summary, measure_question, summarize
from documind.evaluation.questions import ExpectedSource
from documind.rag.retrieval.service import FoundChunk

SOURCE = ExpectedSource("library.pdf", page=9, quote="Books are returned within 21 days.")
OTHER_CHUNK = FoundChunk(1, "other.pdf", page_start=1, page_end=1, text="Something else.")


def make_chunk(
    text: str = "Article 4. Books are returned within 21 days. Magazines are not borrowed.",
    file_name: str = "library.pdf",
    page_start: int = 9,
    page_end: int = 9,
) -> FoundChunk:
    return FoundChunk(2, file_name, page_start, page_end, text)


def test_rank_is_the_place_of_the_first_correct_chunk() -> None:
    found = [OTHER_CHUNK, OTHER_CHUNK, make_chunk(), make_chunk()]

    assert measure_question([SOURCE], found) == QuestionResult(source_ranks=(3,), page_ranks=(3,))


@pytest.mark.parametrize(
    ("page_start", "page_end", "expected_rank"),
    [(8, 9, 1), (9, 10, 1), (8, 10, 1), (7, 8, None), (10, 11, None)],
)
def test_chunk_over_several_pages_covers_each_of_them(
    page_start: int, page_end: int, expected_rank: int | None
) -> None:
    result = measure_question([SOURCE], [make_chunk(page_start=page_start, page_end=page_end)])

    assert result.source_ranks == (expected_rank,)


def test_right_text_in_another_document_does_not_count() -> None:
    result = measure_question([SOURCE], [make_chunk(file_name="other.pdf")])

    assert result == QuestionResult(source_ranks=(None,), page_ranks=(None,))


def test_another_text_from_the_right_page_counts_only_as_the_page() -> None:
    result = measure_question([SOURCE], [make_chunk("Books are kept dry."), make_chunk()])

    assert result == QuestionResult(source_ranks=(2,), page_ranks=(1,))


@pytest.mark.parametrize(
    ("quote", "text", "is_found"),
    [
        # A table row in a chunk has column names between the values.
        ("204 Reading room, Hall", "Code: 204; Place: Reading room, Hall", True),
        ("open 8 / 16", "OPEN: 8-16", True),
        ("from 5 to 5", "from 5 to 6", False),
        ("Šetalište", "šetalište", True),
        ("21 days", "210 days", False),
    ],
)
def test_words_are_compared_without_their_order_case_and_punctuation(
    quote: str, text: str, is_found: bool
) -> None:
    result = measure_question([ExpectedSource("library.pdf", 9, quote)], [make_chunk(text)])

    assert (result.source_ranks == (1,)) is is_found


def test_one_chunk_can_have_several_sources() -> None:
    second = ExpectedSource("library.pdf", page=9, quote="Magazines are not borrowed.")

    assert measure_question([SOURCE, second], [make_chunk()]).source_ranks == (1, 1)


def test_chunks_after_the_first_20_are_ignored() -> None:
    result = measure_question([SOURCE], [OTHER_CHUNK] * 20 + [make_chunk()])

    assert result.source_ranks == (None,)


@pytest.mark.parametrize(
    ("ranks", "recall_at_5", "recall_at_20", "reciprocal_rank"),
    [
        ((1,), 1, 1, 1),
        ((5,), 1, 1, 0.2),
        ((6,), 0, 1, 1 / 6),
        ((None,), 0, 0, 0),
        ((9, 2), 0.5, 1, 0.5),
        ((None, 4), 0.5, 0.5, 0.25),
    ],
)
def test_measures_of_one_question(
    ranks: tuple[int | None, ...], recall_at_5: float, recall_at_20: float, reciprocal_rank: float
) -> None:
    summary = summarize([QuestionResult(source_ranks=ranks, page_ranks=(1,))])

    assert summary == Summary(
        question_count=1,
        recall_at_5=pytest.approx(recall_at_5),
        recall_at_20=pytest.approx(recall_at_20),
        mean_reciprocal_rank=pytest.approx(reciprocal_rank),
        page_recall_at_5=1,
    )


def test_every_question_has_the_same_weight() -> None:
    one_source_found = QuestionResult(source_ranks=(1,), page_ranks=(1,))
    three_sources_missed = QuestionResult(source_ranks=(None,) * 3, page_ranks=(1, None, None))

    summary = summarize([one_source_found, three_sources_missed])

    assert (summary.question_count, summary.recall_at_5) == (2, 0.5)
    assert summary.page_recall_at_5 == pytest.approx(2 / 3)
