import pytest

from documind.rag.reading.page import Page, Table, TextLine
from documind.rag.reading.postprocessing.page_warnings import PageWarning, page_warnings

LINE = TextLine("Knjiga se vraća u roku od 21 dan.", top=60)


@pytest.mark.parametrize(
    ("blocks", "broken_character_share", "expected"),
    [
        ((LINE,), 0, []),
        ((Table((("Knjiga", "21 dan"),)),), 0, []),
        ((LINE,), 0.029, []),
        ((LINE,), 0.03, [PageWarning.BROKEN_CHARACTERS]),
        ((), 0, [PageWarning.NOTHING_FOUND]),
    ],
    ids=["clean", "only a table", "few bad letters", "broken font", "empty"],
)
def test_suspicious_page_gives_a_warning(
    blocks: tuple[TextLine | Table, ...],
    broken_character_share: float,
    expected: list[PageWarning],
) -> None:
    page = Page(number=1, blocks=blocks, broken_character_share=broken_character_share)

    assert page_warnings(page) == expected
