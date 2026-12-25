import pytest

from documind.rag.reading.page import Page, Table, TextLine
from documind.rag.reading.postprocessing.repeated_lines import remove_repeated_lines


def make_page(number: int, *blocks: TextLine | Table) -> Page:
    return Page(number=number, blocks=blocks, broken_character_share=0)


def test_footer_with_page_number_is_removed_and_the_rest_stays() -> None:
    table = Table((("Type", "Period"),))
    pages = [make_page(1, TextLine("Library rules", 300))] + [
        make_page(n, TextLine(f"Text {'abc'[n - 2]}", 60), table, TextLine(f"Page {n}", 800.4))
        for n in (2, 3, 4)
    ]

    cleaned = remove_repeated_lines(pages)

    assert [page.blocks for page in cleaned] == [
        (TextLine("Library rules", 300),),
        (TextLine("Text a", 60), table),
        (TextLine("Text b", 60), table),
        (TextLine("Text c", 60), table),
    ]


def test_small_difference_in_height_is_still_the_same_footer() -> None:
    pages = [make_page(n, TextLine("Library", top)) for n, top in enumerate((800, 801, 800.6))]

    assert all(page.blocks == () for page in remove_repeated_lines(pages))


@pytest.mark.parametrize(
    "tops",
    [(60, 60, 60, None, None, None, None), (60, 200, 340, 480), (60, 60)],
    ids=["on fewer than half of the pages", "at different heights", "too few pages to tell"],
)
def test_heading_that_recurs_is_kept(tops: tuple[float | None, ...]) -> None:
    pages = [
        make_page(
            number, TextLine(f"Article {number}", top) if top else TextLine("abcdefg"[number], 9)
        )
        for number, top in enumerate(tops)
    ]

    assert remove_repeated_lines(pages) == pages


def test_scanned_pages_do_not_hide_a_repeated_footer() -> None:
    digital = [make_page(n, TextLine("Library", 800)) for n in (1, 2, 3)]
    scanned = [make_page(n) for n in range(4, 20)]

    assert all(page.blocks == () for page in remove_repeated_lines(digital + scanned))
