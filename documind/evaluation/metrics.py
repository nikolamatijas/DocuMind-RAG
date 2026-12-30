"""Calculates how well search found the expected sources."""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import mean

from documind.evaluation.questions import ExpectedSource
from documind.rag.retrieval.service import FoundChunk

# The goal of the phase applies to the first 5 chunks. The first 20 show whether a source that
# was missed is at least close.
GOAL_RANK = 5
WIDE_RANK = 20


@dataclass(frozen=True)
class QuestionResult:
    """The rank of the first correct chunk for each expected source, or None if there is none."""

    source_ranks: tuple[int | None, ...]
    # The same, but any chunk from the right page is enough.
    page_ranks: tuple[int | None, ...]

    @property
    def reciprocal_rank(self) -> float:
        """Return 1 when the first correct chunk is on the first place, 1/2 on the second..."""
        ranks = [rank for rank in self.source_ranks if rank is not None]
        return 1 / min(ranks) if ranks else 0.0


@dataclass(frozen=True)
class Summary:
    """Averages in which every question has the same weight, however many sources it has."""

    question_count: int
    recall_at_5: float
    recall_at_20: float
    mean_reciprocal_rank: float
    page_recall_at_5: float


def measure_question(
    sources: Sequence[ExpectedSource], found: Sequence[FoundChunk]
) -> QuestionResult:
    """Compare the found chunks, the best one first, with the sources of one question."""
    first_chunks = found[:WIDE_RANK]
    return QuestionResult(
        source_ranks=tuple(
            _first_rank([_answers(chunk, source) for chunk in first_chunks]) for source in sources
        ),
        page_ranks=tuple(
            _first_rank([_covers_page(chunk, source) for chunk in first_chunks])
            for source in sources
        ),
    )


def summarize(results: Sequence[QuestionResult]) -> Summary:
    """Return the averages. A question without an answer has no sources and does not belong here."""
    return Summary(
        question_count=len(results),
        recall_at_5=mean(_share_found(result.source_ranks, GOAL_RANK) for result in results),
        recall_at_20=mean(_share_found(result.source_ranks, WIDE_RANK) for result in results),
        mean_reciprocal_rank=mean(result.reciprocal_rank for result in results),
        page_recall_at_5=mean(_share_found(result.page_ranks, GOAL_RANK) for result in results),
    )


def _first_rank(matches: list[bool]) -> int | None:
    return matches.index(True) + 1 if True in matches else None


def _share_found(ranks: tuple[int | None, ...], max_rank: int) -> float:
    return sum(rank is not None and rank <= max_rank for rank in ranks) / len(ranks)


def _covers_page(chunk: FoundChunk, source: ExpectedSource) -> bool:
    return chunk.file_name == source.file_name and chunk.page_start <= source.page <= chunk.page_end


def _answers(chunk: FoundChunk, source: ExpectedSource) -> bool:
    """Tell whether the chunk has all the words of the quote.

    The order of words is not compared, because a table row has column names between its values.
    The page is checked too, because the words of a short quote can be anywhere.
    """
    return _covers_page(chunk, source) and _words(source.quote) <= _words(chunk.text)


def _words(text: str) -> Counter[str]:
    return Counter(re.findall(r"\w+", text.lower()))
