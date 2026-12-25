"""Rules that decide how far the text of a page can be trusted."""

from enum import StrEnum

from documind.rag.reading.page import Page

WARN_BROKEN_CHARACTER_SHARE = 0.03


class PageWarning(StrEnum):
    """Why someone should look at a page that was read without an error."""

    BROKEN_CHARACTERS = "broken_characters"
    # Also a page on which there was only a table of contents.
    NOTHING_FOUND = "nothing_found"


def page_warnings(page: Page) -> list[PageWarning]:
    """Return what looks suspicious on a page, before anything is removed from it."""
    if not page.blocks:
        return [PageWarning.NOTHING_FOUND]
    if page.broken_character_share >= WARN_BROKEN_CHARACTER_SHARE:
        return [PageWarning.BROKEN_CHARACTERS]
    return []
