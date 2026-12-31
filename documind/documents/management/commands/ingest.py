"""Loads the documents from a list into the database."""

import logging
from argparse import ArgumentParser
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from documind.documents.enums import DateSource
from documind.documents.source_list import ListedDocument, SourceListError, read_source_list
from documind.rag.configuration import build_document_loader
from documind.rag.loading.service import DocumentLoader, LoadOutcome, LoadResult, SourceDocument
from documind.rag.reading.errors import DocumentReadError

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Loads the PDFs listed in metadata.yaml. Documents that did not change are skipped."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("directory", type=Path, help="Has metadata.yaml and the PDFs.")

    def handle(self, *, directory: Path, **options: object) -> None:
        try:
            documents = read_source_list(directory)
            loader = build_document_loader()
        except (SourceListError, DocumentReadError) as error:
            raise CommandError(str(error)) from error

        failed: list[str] = []
        skipped_count = 0
        for position, document in enumerate(documents, start=1):
            label = f"{position}/{len(documents)} {document.name}"
            try:
                result = _load(loader, document)
            except Exception as error:
                # Whatever is wrong with one document, the others can still be loaded.
                logger.exception("Document %s was not loaded", document.name)
                failed.append(document.name)
                self.stdout.write(self.style.ERROR(f"{label}: FAILED, {error}"))
                continue
            skipped_count += result.outcome == LoadOutcome.SKIPPED
            self.stdout.write(f"{label}: {_describe(result)}")

        loaded_count = len(documents) - skipped_count - len(failed)
        self.stdout.write(
            f"Loaded: {loaded_count}, skipped: {skipped_count}, failed: {len(failed)}"
        )
        if failed:
            raise CommandError(f"These documents were not loaded: {', '.join(failed)}")


def _load(loader: DocumentLoader, document: ListedDocument) -> LoadResult:
    return loader.load(
        SourceDocument(
            name=document.name,
            file_name=document.path.name,
            content=document.path.read_bytes(),
            document_date=document.document_date,
            # A person wrote the date into the list.
            date_source=DateSource.MANUAL,
        )
    )


def _describe(result: LoadResult) -> str:
    if result.outcome == LoadOutcome.SKIPPED:
        return result.outcome
    description = f"{result.outcome}, {result.chunk_count} chunks"
    for page in result.suspicious_pages:
        description += f", look at page {page.page_number} ({page.warning})"
    return description
