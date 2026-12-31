"""Shows how well search finds the answers to the confirmed questions."""

from argparse import ArgumentParser
from collections.abc import Iterator
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from documind.documents.availability import available_documents
from documind.evaluation.metrics import GOAL_RANK, WIDE_RANK, Summary, summarize
from documind.evaluation.questions import Category, QuestionsError, read_questions
from documind.evaluation.service import (
    MeasuredQuestion,
    SearchedData,
    describe_searched_data,
    measure_questions,
)
from documind.rag.configuration import build_semantic_search
from documind.rag.embeddings.errors import EmbeddingError

# Questions for the final check will be in another file, so that nothing is tuned against them.
DEFAULT_QUESTIONS = Path("source/evaluation/questions.yaml")


class Command(BaseCommand):
    help = "Measures search with the confirmed questions. Changes nothing in the database."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("questions", type=Path, nargs="?", default=DEFAULT_QUESTIONS)

    def handle(self, *, questions: Path, **options: object) -> None:
        documents = available_documents()
        data = describe_searched_data(documents)
        if not data.chunk_count:
            raise CommandError("There are no chunks in the database. Run ingest first.")
        try:
            all_questions = read_questions(questions)
            measured = measure_questions(all_questions, build_semantic_search(), documents)
        except (QuestionsError, EmbeddingError) as error:
            raise CommandError(str(error)) from error
        if not measured:
            raise CommandError("None of the questions has an answer that search could find.")

        lines = [
            *_describe_data(data),
            "",
            *_describe_averages(measured),
            f"Questions without an answer, not measured: {len(all_questions) - len(measured)}",
            "",
            f"Sources that are not among the first {GOAL_RANK}:",
            *(_describe_missed(measured) or ["none"]),
        ]
        self.stdout.write("\n".join(lines))


def _describe_data(data: SearchedData) -> Iterator[str]:
    yield "Search: semantic"
    yield f"Data: {data.document_count} documents, {data.chunk_count} chunks"
    for settings in data.processing_settings:
        yield f"Processing: {settings}"


def _describe_averages(measured: list[MeasuredQuestion]) -> Iterator[str]:
    yield f"{'':<12}{'questions':>10}{'Recall@5':>10}{'Recall@20':>11}{'MRR':>7}{'page@5':>8}"
    yield _describe_summary("all", summarize([item.result for item in measured]))
    for category in Category:
        results = [item.result for item in measured if item.question.category == category]
        if results:
            yield _describe_summary(category, summarize(results))


def _describe_summary(name: str, summary: Summary) -> str:
    return (
        f"{name:<12}{summary.question_count:>10}{summary.recall_at_5:>10.0%}"
        f"{summary.recall_at_20:>11.0%}{summary.mean_reciprocal_rank:>7.2f}"
        f"{summary.page_recall_at_5:>8.0%}"
    )


def _describe_missed(measured: list[MeasuredQuestion]) -> list[str]:
    lines = []
    for item in measured:
        ranks = zip(item.result.source_ranks, item.result.page_ranks, strict=True)
        for number, (source_rank, page_rank) in enumerate(ranks, start=1):
            if source_rank is not None and source_rank <= GOAL_RANK:
                continue
            lines.append(
                f"{item.question.question_id} source {number}: {_describe_rank(source_rank)}"
                f" (right page: {_describe_rank(page_rank)})"
            )
    return lines


def _describe_rank(rank: int | None) -> str:
    return f"not in the first {WIDE_RANK}" if rank is None else f"place {rank}"
