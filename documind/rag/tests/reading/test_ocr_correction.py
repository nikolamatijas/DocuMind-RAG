import pytest

from documind.rag.reading.adapters.ocr_correction import CorrectedLine, correct_dotless_i


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("prava ı obaveze", "prava i obaveze"),
        ("ız čitaonice ılı magacina", "iz čitaonice ili magacina"),
        ("Članovı", "Članovi"),
        ("Kı", "Ki"),
        ("ČLANOVı BIBLIOTEKE", "ČLANOVI BIBLIOTEKE"),
        ("(ı/ılı) knjige,", "(i/ili) knjige,"),
        ("knjıžnıca", "knjižnica"),
    ],
)
def test_letter_is_corrected_when_the_word_shows_what_it_was(line: str, expected: str) -> None:
    result = correct_dotless_i(line)

    assert result == CorrectedLine(expected, corrected_count=line.count("ı"), uncertain_count=0)


@pytest.mark.parametrize(
    "line",
    [
        "rok od 2ı dan",
        "tačka 1.ı pravila",
        "autor Yıldız",
        "autor Işık",
        ": ı",
        "ı",
        "ıı",
        "čıTAonıca",
    ],
    ids=[
        "next to a digit",
        "numbering",
        "foreign letter y",
        "foreign letter ş",
        "alone among marks",
        "alone",
        "only this letter",
        "mixed case",
    ],
)
def test_doubtful_letter_is_left_and_counted(line: str) -> None:
    result = correct_dotless_i(line)

    assert result == CorrectedLine(line, corrected_count=0, uncertain_count=line.count("ı"))


def test_counts_both_kinds_in_one_line() -> None:
    result = correct_dotless_i("knjige ı časopisi, rok 2ı dan")

    assert result == CorrectedLine("knjige i časopisi, rok 2ı dan", 1, 1)


@pytest.mark.parametrize("line", ["", "  član 1  stav 2 ", "Rok važi i za đake."])
def test_text_without_the_letter_is_unchanged(line: str) -> None:
    assert correct_dotless_i(line) == CorrectedLine(line, 0, 0)
