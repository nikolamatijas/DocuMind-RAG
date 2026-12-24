"""Rules that decide how far the text embedded in a page can be trusted."""

from enum import StrEnum

from documind.rag.reading.page import PdfPage

# Pages with fewer embedded characters go to OCR. Above zero, so that a scan with
# a digitally added page number is not mistaken for a page that has its text.
OCR_MIN_CHARACTERS = 50

# Pages that keep their embedded text but may have a broken font.
WARN_BROKEN_CHARACTER_SHARE = 0.03


class PageWarning(StrEnum):
    """Why someone should look at a page that was read without an error."""

    BROKEN_CHARACTERS = "broken_characters"
    OCR_FOUND_NOTHING = "ocr_found_nothing"


def needs_ocr(page: PdfPage, min_characters: int = OCR_MIN_CHARACTERS) -> bool:
    """Tell whether the page has too little embedded text, not counting whitespace."""
    return sum(not character.isspace() for character in page.text) < min_characters


def page_warnings(page: PdfPage) -> list[PageWarning]:
    """Return what looks suspicious. A page that goes to OCR is not judged by its text."""
    if needs_ocr(page):
        return []
    warnings = []
    if page.broken_character_share >= WARN_BROKEN_CHARACTER_SHARE:
        warnings.append(PageWarning.BROKEN_CHARACTERS)
    return warnings
