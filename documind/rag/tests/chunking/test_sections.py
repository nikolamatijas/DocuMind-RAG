from documind.rag.chunking.sections import Section, SectionBlock, split_into_sections
from documind.rag.reading.page import Page, Table, TextLine


def heading(text: str, level: int = 1) -> TextLine:
    return TextLine(text, top=60, heading_level=level)


def line(text: str) -> TextLine:
    return TextLine(text, top=60)


def make_page(number: int, *blocks: TextLine | Table) -> Page:
    return Page(number=number, blocks=blocks, broken_character_share=0.0)


def paths_of(sections: list[Section]) -> list[tuple[str, ...]]:
    return [section.heading_path for section in sections]


def test_section_has_everything_below_its_heading_but_not_the_heading_itself() -> None:
    period, fee = line("Books are returned within 21 days."), line("The fee is 10 euros.")
    table = Table((("Type", "Period"), ("Book", "21 days")))
    page = make_page(1, heading("Loan periods"), period, table, heading("Membership"), fee)

    assert split_into_sections([page]) == [
        Section(("Loan periods",), (SectionBlock(1, period), SectionBlock(1, table))),
        Section(("Membership",), (SectionBlock(1, fee),)),
    ]


def test_section_that_continues_on_the_next_page_keeps_the_page_of_each_block() -> None:
    first, second = line("Books are returned within 21 days."), line("Magazines within 7 days.")
    pages = [make_page(3, heading("Loan periods"), first), make_page(4, second)]

    assert split_into_sections(pages) == [
        Section(("Loan periods",), (SectionBlock(3, first), SectionBlock(4, second)))
    ]


def test_text_before_the_first_heading_is_a_section_without_headings() -> None:
    introduction = line("Valid from 1 January.")
    page = make_page(1, introduction, heading("Loan periods"), line("The period is 21 days."))

    sections = split_into_sections([page])

    assert sections[0] == Section((), (SectionBlock(1, introduction),))
    assert paths_of(sections) == [(), ("Loan periods",)]


def test_document_without_headings_is_one_section() -> None:
    pages = [make_page(1, line("The period is 21 days.")), make_page(2, line("The fee is 10."))]

    assert paths_of(split_into_sections(pages)) == [()]


def test_heading_gets_all_wider_headings_above_it() -> None:
    page = make_page(
        1,
        heading("2. Loans"),
        line("Members can borrow books."),
        heading("2.1 Periods", level=2),
        line("The period is 21 days."),
        heading("2.1.1 Extension", level=3),
        line("The period can be extended once."),
        heading("3. Membership"),
        line("The fee is 10 euros."),
    )

    assert paths_of(split_into_sections([page])) == [
        ("2. Loans",),
        ("2. Loans", "2.1 Periods"),
        ("2. Loans", "2.1 Periods", "2.1.1 Extension"),
        ("3. Membership",),
    ]


def test_wider_heading_applies_to_every_section_until_the_next_one() -> None:
    page = make_page(
        1,
        heading("CHAPTER I"),
        heading("Article 1", level=2),
        line("The library is open to everyone."),
        heading("Article 2", level=2),
        line("Members can borrow books."),
        heading("CHAPTER II"),
        heading("Article 3", level=2),
        line("The fee is 10 euros."),
    )

    assert paths_of(split_into_sections([page])) == [
        ("CHAPTER I", "Article 1"),
        ("CHAPTER I", "Article 2"),
        ("CHAPTER II", "Article 3"),
    ]


def test_heading_after_a_skipped_level_gets_the_closest_wider_one() -> None:
    page = make_page(
        1,
        heading("Loans"),
        line("Members can borrow books."),
        heading("Extension", level=3),
        line("The period can be extended once."),
        heading("Periods", level=2),
        line("The period is 21 days."),
    )

    assert paths_of(split_into_sections([page])) == [
        ("Loans",),
        ("Loans", "Extension"),
        ("Loans", "Periods"),
    ]


def test_heading_without_text_goes_only_into_the_next_section_of_the_same_level() -> None:
    page = make_page(
        1,
        heading("CHAPTER II"),
        heading("LOANS"),
        heading("Article 4"),
        line("Members can borrow books."),
        heading("Article 5"),
        line("The period is 21 days."),
    )

    assert paths_of(split_into_sections([page])) == [
        ("CHAPTER II", "LOANS", "Article 4"),
        ("Article 5",),
    ]


def test_parent_without_text_is_not_repeated_in_the_path() -> None:
    page = make_page(
        1,
        heading("2. Loans"),
        heading("2.1 Periods", level=2),
        line("The period is 21 days."),
        heading("2.2 Limits", level=2),
        line("Up to 5 books."),
    )

    assert paths_of(split_into_sections([page])) == [
        ("2. Loans", "2.1 Periods"),
        ("2. Loans", "2.2 Limits"),
    ]


def test_heading_at_the_end_becomes_the_text_of_its_own_section() -> None:
    last = heading("Annex: Application form")
    page = make_page(5, heading("Membership"), line("The fee is 10 euros."), last)

    assert split_into_sections([page])[1] == Section((), (SectionBlock(5, last),))


def test_empty_document_has_no_sections() -> None:
    assert split_into_sections([make_page(1)]) == []
