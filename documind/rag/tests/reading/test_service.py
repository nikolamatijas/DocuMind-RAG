import pytest

from documind.rag.configuration import build_document_reader
from documind.rag.reading.adapters.docling.parser import DoclingParser
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.page import Page, Table, TextLine
from documind.rag.reading.postprocessing.page_warnings import PageWarning
from documind.rag.reading.service import DocumentReader, SuspiciousPage


class FakeParser:
    """Returns prepared pages, or fails with a prepared error."""

    def __init__(self, result: list[Page] | DocumentReadError) -> None:
        self.result = result

    def parse(self, content: bytes) -> list[Page]:
        if isinstance(self.result, DocumentReadError):
            raise self.result
        return self.result


def make_page(number: int, *blocks: TextLine | Table, broken: float = 0) -> Page:
    return Page(number=number, blocks=blocks, broken_character_share=broken)


def read(*pages: Page) -> list[tuple[int, tuple[TextLine | Table, ...]]]:
    result = DocumentReader(FakeParser(list(pages))).read(b"%PDF")
    return [(page.number, page.blocks) for page in result.pages]


def test_headers_are_removed_but_a_heading_at_the_page_top_stays() -> None:
    header, heading = TextLine("Library rules", top=30), TextLine("Article 10.", top=60)
    rule = TextLine("Books are returned within 21 days.", top=90)

    pages = read(make_page(1, header, rule), make_page(2, header, heading), make_page(3, header))

    assert pages == [(1, (rule,)), (2, (heading,)), (3, ())]


def test_contents_page_is_left_out_and_the_others_keep_their_numbers() -> None:
    headings = [f"Chapter {name}" for name in ("one", "two", "three", "four", "five")]
    contents = [TextLine(f"{text} ..... 2", top=60) for text in headings]
    chapters = [TextLine(text, top=60) for text in headings]

    assert read(make_page(1, *contents), make_page(2, *chapters)) == [(2, tuple(chapters))]


def test_suspicious_pages_are_loaded_and_reported() -> None:
    line = TextLine("Books are returned within 21 days.", top=60)
    parser = FakeParser([make_page(1, line), make_page(2), make_page(3, line, broken=0.5)])

    result = DocumentReader(parser).read(b"%PDF")

    assert [page.number for page in result.pages] == [1, 2, 3]
    assert result.suspicious_pages == [
        SuspiciousPage(2, PageWarning.NOTHING_FOUND),
        SuspiciousPage(3, PageWarning.BROKEN_CHARACTERS),
    ]


def test_document_that_cannot_be_read_is_an_error() -> None:
    reader = DocumentReader(FakeParser(DocumentReadError("Docling failed.", page_number=2)))

    with pytest.raises(DocumentReadError) as caught:
        reader.read(b"%PDF")

    assert caught.value.page_number == 2


def test_documents_are_read_with_docling() -> None:
    assert isinstance(build_document_reader().parser, DoclingParser)
