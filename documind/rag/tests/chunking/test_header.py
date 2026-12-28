from documind.rag.chunking.header import write_header


def fits_six_words(text: str) -> bool:
    return len(text.replace("›", "").split()) <= 6


def test_header_has_the_document_name_and_all_headings() -> None:
    header = write_header("Library rules", ("2. Loans", "2.1 Periods"), fits_six_words)

    assert header == "Library rules › 2. Loans › 2.1 Periods"


def test_header_without_headings_is_the_document_name() -> None:
    assert write_header("Library rules", (), fits_six_words) == "Library rules"


def test_outer_headings_are_dropped_first_and_only_as_many_as_needed() -> None:
    path = ("CHAPTER II", "LOANS", "Article 4")

    assert write_header("Library rules", path, fits_six_words) == (
        "Library rules › LOANS › Article 4"
    )


def test_end_is_cut_when_the_closest_heading_does_not_fit() -> None:
    header = write_header("Library rules", ("Periods for books and other items",), fits_six_words)

    assert header == "Library rules › Periods for books and"
