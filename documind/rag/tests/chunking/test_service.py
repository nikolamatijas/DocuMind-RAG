from documind.rag.chunking.service import ChunkLimits, DocumentChunker, TextChunk
from documind.rag.reading.page import Page, Table, TextLine

DOCUMENT_NAME = "Library rules"


def heading(text: str) -> TextLine:
    return TextLine(text, top=60, heading_level=1)


def line(text: str) -> TextLine:
    return TextLine(text, top=60)


def make_page(number: int, *blocks: TextLine | Table) -> Page:
    return Page(number=number, blocks=blocks, broken_character_share=0.0)


def split(*pages: Page, max_text_tokens: int = 6) -> list[TextChunk]:
    """Split with words counted as tokens, so that the limits are easy to follow."""
    limits = ChunkLimits(max_text_tokens=max_text_tokens, max_header_tokens=20)
    chunker = DocumentChunker(count_tokens=lambda text: len(text.split()), limits=limits)
    return chunker.split(list(pages), DOCUMENT_NAME)


def texts_of(chunks: list[TextChunk]) -> list[str]:
    return [chunk.text for chunk in chunks]


def test_section_that_fits_is_one_chunk_with_its_header_and_pages() -> None:
    first = make_page(3, heading("Loan periods"), line("Books: 21 days."))
    second = make_page(4, line("Magazines: 7 days."))

    chunks = split(first, second)

    assert chunks == [
        TextChunk(
            text="Books: 21 days.\nMagazines: 7 days.",
            header="Library rules › Loan periods",
            heading_path=("Loan periods",),
            page_start=3,
            page_end=4,
        )
    ]
    assert chunks[0].text_for_embedding == (
        "Library rules › Loan periods\nBooks: 21 days.\nMagazines: 7 days."
    )


def test_short_sections_are_not_merged() -> None:
    page = make_page(1, heading("Loans"), line("21 days."), heading("Fee"), line("10 euros."))

    assert texts_of(split(page)) == ["21 days.", "10 euros."]


def test_long_section_is_split_between_paragraphs_without_overlap() -> None:
    first = make_page(1, heading("Loans"), line("one two three"), line("four five"))
    second = make_page(2, line("six seven eight"))

    chunks = split(first, second)

    assert texts_of(chunks) == ["one two three\nfour five", "six seven eight"]
    assert [(chunk.page_start, chunk.page_end) for chunk in chunks] == [(1, 1), (2, 2)]
    assert {chunk.header for chunk in chunks} == {"Library rules › Loans"}


def test_table_that_does_not_fit_in_the_rest_of_a_chunk_moves_whole() -> None:
    table = Table((("Book", "21"), ("Magazine", "7")))

    chunks = split(make_page(1, line("one two three"), table))

    assert texts_of(chunks) == ["one two three", "Book; 21\nMagazine; 7"]


def test_table_that_is_too_long_is_split_between_rows() -> None:
    table = Table((("Type", "Days"), ("Book", "21"), ("Magazine", "7")), has_header=True)

    chunks = split(make_page(1, line("one two"), table))

    assert texts_of(chunks) == ["one two\nType: Book; Days: 21", "Type: Magazine; Days: 7"]


def test_no_chunk_is_over_the_limit_and_no_word_is_lost() -> None:
    paragraph = " ".join(f"word{number}" for number in range(50))

    texts = texts_of(split(make_page(1, line(paragraph))))

    assert max(len(text.split()) for text in texts) == 6
    assert " ".join(texts) == paragraph
