"""Turns scanned pages upright. Tesseract only finds the angle, it does not read the text.

Docling reads the letters of a turned page, but mixes up the order of its text and the
rows and columns of its tables, and does not report that anything is wrong.
"""

import re
import subprocess
from io import BytesIO

import pypdfium2

from documind.rag.reading.errors import DocumentReadError

# Pages with more embedded characters are not scans. Above zero, because a scan can have
# a digitally added page number.
_SCAN_MAX_CHARACTERS = 50
# The angle was right on all scans of the corpus at this sharpness.
_DPI = 300
_POINTS_PER_INCH = 72
_TIMEOUT_SECONDS = 120
# What Tesseract prints when a page has too little text to tell which way it is turned.
_TOO_LITTLE_TEXT = "Too few characters"


def turn_scans_upright(content: bytes) -> bytes:
    """Return the PDF with turned scans marked as turned. The images in it stay the same."""
    try:
        with pypdfium2.PdfDocument(content) as document:
            is_changed = False
            for index in range(len(document)):
                is_changed |= _turn_upright(document[index], page_number=index + 1)
            if not is_changed:
                return content
            output = BytesIO()
            document.save(output)
            return output.getvalue()
    except pypdfium2.PdfiumError as error:
        raise DocumentReadError("The PDF cannot be opened.") from error


def _turn_upright(page: pypdfium2.PdfPage, page_number: int) -> bool:
    """Return whether the page had to be turned."""
    if not _needs_rotation_check(page):
        return False
    angle = _find_angle(_make_image(page), page_number)
    if angle == 0:
        return False
    page.set_rotation((page.get_rotation() + angle) % 360)
    return True


def _needs_rotation_check(page: pypdfium2.PdfPage) -> bool:
    text = page.get_textpage().get_text_range()
    return sum(not character.isspace() for character in text) < _SCAN_MAX_CHARACTERS


def _make_image(page: pypdfium2.PdfPage) -> bytes:
    png = BytesIO()
    image = page.render(scale=_DPI / _POINTS_PER_INCH, grayscale=True).to_pil()
    image.save(png, format="PNG", dpi=(_DPI, _DPI))
    return png.getvalue()


def _find_angle(image: bytes, page_number: int) -> int:
    """Return how far to turn the page clockwise: 0, 90, 180 or 270 degrees."""
    try:
        result = subprocess.run(  # noqa: S603 - fixed program and options, no user input
            ["/usr/bin/tesseract", "-", "-", "--dpi", str(_DPI), "--psm", "0", "-l", "osd"],
            input=image,
            capture_output=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise DocumentReadError("Finding the page rotation took too long.", page_number) from error
    except OSError as error:
        raise DocumentReadError("Tesseract cannot be started.", page_number) from error
    found = re.search(r"^Rotate: (\d+)$", result.stdout.decode(), re.MULTILINE)
    if result.returncode == 0 and found:
        return int(found[1])
    if _TOO_LITTLE_TEXT in result.stderr.decode():
        return 0
    raise DocumentReadError(
        f"Tesseract cannot find the page rotation, exit code {result.returncode}.", page_number
    )
