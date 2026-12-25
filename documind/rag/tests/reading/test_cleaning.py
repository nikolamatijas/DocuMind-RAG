import pytest

from documind.rag.reading.cleaning import remove_contents_pages, remove_repeated_lines
from documind.rag.reading.page import PdfPage, Table, TextLine


def make_page(number: int, *blocks: TextLine | Table) -> PdfPage:
    return PdfPage(number=number, blocks=blocks, broken_character_share=0)


def test_footer_with_page_number_is_removed_and_the_rest_stays() -> None:
    table = Table((("Vrsta", "Rok"),))
    pages = [make_page(1, TextLine("Pravila biblioteke", 300))] + [
        make_page(n, TextLine(f"Tekst {'abc'[n - 2]}", 60), table, TextLine(f"Strana {n}", 800.4))
        for n in (2, 3, 4)
    ]

    cleaned = remove_repeated_lines(pages)

    assert [page.blocks for page in cleaned] == [
        (TextLine("Pravila biblioteke", 300),),
        (TextLine("Tekst a", 60), table),
        (TextLine("Tekst b", 60), table),
        (TextLine("Tekst c", 60), table),
    ]


def test_small_difference_in_height_is_still_the_same_footer() -> None:
    pages = [make_page(n, TextLine("Biblioteka", top)) for n, top in enumerate((800, 801, 800.6))]

    assert all(page.blocks == () for page in remove_repeated_lines(pages))


@pytest.mark.parametrize(
    "tops",
    [(60, 60, 60, None, None, None, None), (60, 200, 340, 480), (60, 60)],
    ids=["on fewer than half of the pages", "at different heights", "too few pages to tell"],
)
def test_heading_that_recurs_is_kept(tops: tuple[float | None, ...]) -> None:
    pages = [
        make_page(
            number, TextLine(f"Član {number}", top) if top else TextLine("abcdefg"[number], 9)
        )
        for number, top in enumerate(tops)
    ]

    assert remove_repeated_lines(pages) == pages


def test_scanned_pages_do_not_hide_a_repeated_footer() -> None:
    digital = [make_page(n, TextLine("Biblioteka", 800)) for n in (1, 2, 3)]
    scanned = [make_page(n) for n in range(4, 20)]

    assert all(page.blocks == () for page in remove_repeated_lines(digital + scanned))


HEADINGS = ["Uvod", "Članarina", "Rok za vraćanje", "Zakasnina", "Čitaonica"]


def make_text_page(number: int, lines: list[str]) -> PdfPage:
    return make_page(number, *(TextLine(line, top=60 + 14 * n) for n, line in enumerate(lines)))


def make_chapters(first_page: int) -> list[PdfPage]:
    return [
        make_text_page(first_page + n, [f"{n + 1}. {heading}", f"Tekst poglavlja {'abcde'[n]}"])
        for n, heading in enumerate(HEADINGS)
    ]


@pytest.mark.parametrize(
    "entries",
    [
        [f"{n}. {heading}" for n, heading in enumerate(HEADINGS, start=1)],
        [f"{n}. {heading} ........ {n + 2}" for n, heading in enumerate(HEADINGS, start=1)],
        [f"{heading} . . . . {n}" for n, heading in enumerate(HEADINGS, start=3)],
        [heading.upper() for heading in HEADINGS],
        ["Contents", *HEADINGS, "Naslov prelomljen", "u dva reda"],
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
    cover = make_text_page(1, ["Pravila biblioteke"])
    contents = make_text_page(2, entries)
    chapters = make_chapters(first_page=3)

    assert remove_contents_pages([cover, contents, *chapters]) == [cover, *chapters]


def test_contents_that_continue_on_the_next_page_are_dropped_whole() -> None:
    more_headings = [f"Prilog {letter}" for letter in "abcde"]
    contents = [make_text_page(1, HEADINGS), make_text_page(2, more_headings)]
    body = [*make_chapters(first_page=3), make_text_page(8, more_headings)]

    assert remove_contents_pages([*contents, *body]) == body


@pytest.mark.parametrize(
    "lines",
    [
        [],
        ["Uvod"],
        ["Sadržaj", "Paket sadrži knjigu,", "člansku kartu,", "vodič", "i torbu."],
        ["Uvod", "Članarina", "prvi red", "drugi red", "treći red"],
    ],
    ids=["no text", "title page", "opens with the word for contents", "fewer than half"],
)
def test_other_pages_are_kept(lines: list[str]) -> None:
    pages = [make_text_page(1, lines), *make_chapters(first_page=2)]

    assert remove_contents_pages(pages) == pages


def test_lines_that_only_start_with_a_short_later_line_do_not_count() -> None:
    text = make_text_page(1, [f"Knjiga {letter} se vraća na vrijeme." for letter in "abcde"])
    pages = [text, make_text_page(2, ["Knjiga"])]

    assert remove_contents_pages(pages) == pages


def test_summary_that_repeats_earlier_headings_is_kept() -> None:
    pages = [*make_chapters(first_page=1), make_text_page(6, HEADINGS)]

    assert remove_contents_pages(pages) == pages
