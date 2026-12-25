import pytest

from documind.rag.reading.page import Page, TextLine
from documind.rag.reading.postprocessing.contents_pages import remove_contents_pages

HEADINGS = ["Introduction", "Membership fee", "Returning books", "Late fees", "Café"]


def make_text_page(number: int, lines: list[str]) -> Page:
    blocks = tuple(TextLine(line, top=60 + 14 * n) for n, line in enumerate(lines))
    return Page(number=number, blocks=blocks, broken_character_share=0)


def make_chapters(first_page: int) -> list[Page]:
    return [
        make_text_page(first_page + n, [f"{n + 1}. {heading}", f"Text of chapter {'abcde'[n]}"])
        for n, heading in enumerate(HEADINGS)
    ]


@pytest.mark.parametrize(
    "entries",
    [
        [f"{n}. {heading}" for n, heading in enumerate(HEADINGS, start=1)],
        [f"{n}. {heading} ........ {n + 2}" for n, heading in enumerate(HEADINGS, start=1)],
        [f"{heading} . . . . {n}" for n, heading in enumerate(HEADINGS, start=3)],
        [heading.upper() for heading in HEADINGS],
        ["Contents", *HEADINGS, "A heading broken", "into two lines"],
        [f"{heading} .......c aaa eaae {n}" for n, heading in enumerate(HEADINGS, start=3)],
    ],
    ids=[
        "same text",
        "dots and page numbers",
        "no numbering",
        "capitals",
        "a few other lines",
        "dots that OCR read as letters",
    ],
)
def test_contents_page_is_dropped_and_others_keep_their_numbers(entries: list[str]) -> None:
    cover = make_text_page(1, ["Library rules"])
    contents = make_text_page(2, entries)
    chapters = make_chapters(first_page=3)

    assert remove_contents_pages([cover, contents, *chapters]) == [cover, *chapters]


def test_contents_that_continue_on_the_next_page_are_dropped_whole() -> None:
    more_headings = [f"Appendix {letter}" for letter in "abcde"]
    contents = [make_text_page(1, HEADINGS), make_text_page(2, more_headings)]
    body = [*make_chapters(first_page=3), make_text_page(8, more_headings)]

    assert remove_contents_pages([*contents, *body]) == body


@pytest.mark.parametrize(
    "lines",
    [
        [],
        ["Introduction"],
        ["Contents", "The package contains a book,", "a membership card,", "a guide", "and a bag."],
        ["Introduction", "Membership fee", "first line", "second line", "third line"],
    ],
    ids=["no text", "title page", "opens with the word for contents", "fewer than half"],
)
def test_other_pages_are_kept(lines: list[str]) -> None:
    pages = [make_text_page(1, lines), *make_chapters(first_page=2)]

    assert remove_contents_pages(pages) == pages


def test_lines_that_only_start_with_a_short_later_line_do_not_count() -> None:
    text = make_text_page(1, [f"Book {letter} is returned on time." for letter in "abcde"])
    pages = [text, make_text_page(2, ["Book"])]

    assert remove_contents_pages(pages) == pages


def test_summary_that_repeats_earlier_headings_is_kept() -> None:
    pages = [*make_chapters(first_page=1), make_text_page(6, HEADINGS)]

    assert remove_contents_pages(pages) == pages
