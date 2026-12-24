"""Page images made with pypdfium2. No other module imports the library."""

from collections.abc import Iterator
from io import BytesIO

import pypdfium2

from documind.rag.reading.interfaces import PdfReadError

_POINTS_PER_INCH = 72


class PdfiumRenderer:
    """Implements PageRenderer."""

    def render_pages(self, content: bytes, page_numbers: list[int], dpi: int) -> Iterator[bytes]:
        page_number = None
        try:
            with pypdfium2.PdfDocument(content) as document:
                for page_number in page_numbers:
                    page = document[page_number - 1]
                    bitmap = page.render(scale=dpi / _POINTS_PER_INCH, grayscale=True)
                    png = BytesIO()
                    bitmap.to_pil().save(png, format="PNG", dpi=(dpi, dpi))
                    page.close()
                    yield png.getvalue()
        except pypdfium2.PdfiumError as error:
            raise PdfReadError("The page cannot be turned into an image.", page_number) from error
