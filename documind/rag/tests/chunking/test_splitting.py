from documind.rag.chunking.splitting import split_row, split_text


def fits_five_words(text: str) -> bool:
    return len(text.split()) <= 5


def fits_ten_characters(text: str) -> bool:
    return len(text) <= 10


def test_text_that_fits_is_not_split() -> None:
    assert split_text("One two. Three four.", fits_five_words) == ["One two. Three four."]


def test_long_text_is_split_between_sentences() -> None:
    text = "One two. Three four five. Six seven eight."

    assert split_text(text, fits_five_words) == ["One two. Three four five.", "Six seven eight."]


def test_long_sentence_is_split_between_words() -> None:
    text = "Start here. One two three four five six seven."

    assert split_text(text, fits_five_words) == [
        "Start here.",
        "One two three four five",
        "six seven.",
    ]


def test_long_word_is_cut() -> None:
    assert split_text("a" * 23, fits_ten_characters) == ["a" * 10, "a" * 10, "a" * 3]


def test_long_row_is_split_between_cells_and_the_first_one_is_repeated() -> None:
    cells = ["Librarian", "keeps the catalogue", "two people", "full time"]

    assert split_row(cells, fits_five_words) == [
        "Librarian; keeps the catalogue",
        "Librarian; two people; full time",
    ]


def test_long_cell_is_split_with_the_first_cell_in_every_part() -> None:
    cells = ["Librarian", "Keeps the catalogue. Helps the members."]

    assert split_row(cells, fits_five_words) == [
        "Librarian; Keeps the catalogue.",
        "Librarian; Helps the members.",
    ]


def test_long_first_cell_is_not_repeated() -> None:
    cells = ["keeps the old catalogue", "two people"]

    assert split_row(cells, fits_five_words) == ["keeps the old catalogue", "two people"]


def test_row_with_one_long_cell_keeps_all_of_its_text() -> None:
    cells = ["Keeps the catalogue. Helps the members."]

    assert split_row(cells, fits_five_words) == ["Keeps the catalogue.", "Helps the members."]
