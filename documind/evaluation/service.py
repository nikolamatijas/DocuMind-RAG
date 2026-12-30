"""Measures the same search that users get."""

from collections.abc import Sequence
from dataclasses import dataclass

from django.db.models import QuerySet

from documind.documents.models import Chunk, Document, DocumentVersion
from documind.evaluation.metrics import WIDE_RANK, QuestionResult, measure_question
from documind.evaluation.questions import Question
from documind.rag.retrieval.service import SemanticSearch


@dataclass(frozen=True)
class MeasuredQuestion:
    question: Question
    result: QuestionResult


@dataclass(frozen=True)
class SearchedData:
    """What was searched, because results can be compared only when this is known."""

    document_count: int
    chunk_count: int
    # More than one means that the documents were not all processed in the same way.
    processing_settings: tuple[str, ...]


def measure_questions(
    questions: Sequence[Question], search: SemanticSearch, documents: QuerySet[Document]
) -> list[MeasuredQuestion]:
    """Search for every question that has an answer. Raise EmbeddingError if search fails."""
    return [
        MeasuredQuestion(
            question,
            measure_question(
                question.sources, search.search(question.text, documents, max_results=WIDE_RANK)
            ),
        )
        for question in questions
        if question.sources
    ]


def describe_searched_data(documents: QuerySet[Document]) -> SearchedData:
    versions = DocumentVersion.objects.filter(is_active=True, document__in=documents)
    all_settings = {
        # The name is different for every document and does not describe the processing.
        ", ".join(f"{key}={value}" for key, value in settings.items() if key != "document_name")
        for settings in versions.values_list("processing_settings", flat=True)
    }
    return SearchedData(
        document_count=len(versions),
        chunk_count=Chunk.objects.filter(document_version__in=versions).count(),
        processing_settings=tuple(sorted(all_settings)),
    )
