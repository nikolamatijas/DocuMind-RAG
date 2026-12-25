"""The error that reading a document can end with."""


class DocumentReadError(Exception):
    """A document cannot be read in full. The page is known when a single one is to blame."""

    def __init__(self, message: str, page_number: int | None = None) -> None:
        super().__init__(message if page_number is None else f"Page {page_number}: {message}")
        self.page_number = page_number
