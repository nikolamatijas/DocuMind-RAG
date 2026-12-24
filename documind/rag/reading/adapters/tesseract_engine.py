"""OCR with Tesseract. No other module runs the program."""

import logging
import re
import subprocess
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from documind.rag.reading.adapters.ocr_correction import correct_dotless_i
from documind.rag.reading.interfaces import OcrError
from documind.rag.reading.page import TextLine

logger = logging.getLogger(__name__)

_LANGUAGE = "srp_latn"
_TIMEOUT_SECONDS = 120
_POINTS_PER_INCH = 72
# What Tesseract prints when a page has too little text to tell which way it is turned.
_TOO_LITTLE_TEXT = "Too few characters"


class TesseractEngine:
    """Implements OcrEngine."""

    def read_lines(self, image: bytes, dpi: int) -> list[TextLine]:
        upright = _turn_upright(_open_image(image), dpi)
        result = _run_tesseract(upright, dpi, "-l", _LANGUAGE, "tsv")
        if result.returncode != 0:
            raise OcrError(f"Tesseract failed with exit code {result.returncode}.")
        return lines_from_tsv(result.stdout.decode(), dpi)


def lines_from_tsv(tsv: str, dpi: int) -> list[TextLine]:
    """Join the words of Tesseract's table into lines and correct the letter "i"."""
    words: dict[tuple[str, ...], list[str]] = {}
    tops: dict[tuple[str, ...], int] = {}
    for row in tsv.splitlines()[1:]:
        level, page, block, paragraph, line, _, _, top, _, _, _, text = row.split("\t")
        key = (page, block, paragraph, line)
        if level == "4":
            tops[key] = int(top)
        elif level == "5" and text.strip():
            words.setdefault(key, []).append(text)

    corrected = {key: correct_dotless_i(" ".join(line)) for key, line in words.items()}
    logger.info(
        "OCR lines=%d corrected_letters=%d uncertain_letters=%d",
        len(corrected),
        sum(line.corrected_count for line in corrected.values()),
        sum(line.uncertain_count for line in corrected.values()),
    )
    return [
        TextLine(text=line.text, top=tops[key] * _POINTS_PER_INCH / dpi)
        for key, line in corrected.items()
    ]


def _open_image(content: bytes) -> Image.Image:
    """Make sure it is an image: Tesseract takes any other input for a list of file names."""
    try:
        image = Image.open(BytesIO(content))
        image.load()
    except (UnidentifiedImageError, OSError) as error:
        raise OcrError("The page image cannot be opened.") from error
    return image


def _turn_upright(image: Image.Image, dpi: int) -> Image.Image:
    result = _run_tesseract(image, dpi, "--psm", "0", "-l", "osd")
    if result.returncode != 0:
        if _TOO_LITTLE_TEXT in result.stderr.decode():
            return image
        raise OcrError(f"Tesseract cannot detect rotation, exit code {result.returncode}.")
    found = re.search(r"^Rotate: (\d+)$", result.stdout.decode(), re.MULTILINE)
    if found is None:
        raise OcrError("Tesseract returned no rotation.")
    # Tesseract gives the clockwise turn that is needed, Pillow turns the other way.
    return image.rotate(-int(found[1]), expand=True)


def _run_tesseract(
    image: Image.Image, dpi: int, *options: str
) -> subprocess.CompletedProcess[bytes]:
    png = BytesIO()
    image.save(png, format="PNG", dpi=(dpi, dpi))
    try:
        return subprocess.run(  # noqa: S603 - fixed program and options, no user input
            ["/usr/bin/tesseract", "-", "-", "--dpi", str(dpi), *options],
            input=png.getvalue(),
            capture_output=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise OcrError(f"Tesseract took longer than {_TIMEOUT_SECONDS} seconds.") from error
    except OSError as error:
        raise OcrError("Tesseract cannot be started.") from error
