import subprocess
from io import BytesIO

import pypdfium2
import pytest

from documind.rag.reading.adapters.tesseract_engine import TesseractEngine, lines_from_tsv
from documind.rag.reading.interfaces import OcrEngine, OcrError
from documind.rag.reading.page import TextLine
from documind.rag.tests.reading.pdf_factory import build_pdf

DPI = 300
LINES = ["Rok za povrat knjige je 21 dan.", "Knjige iz fonda važe i za goste.", "Šteta se prijavi."]


@pytest.fixture
def engine() -> OcrEngine:
    return TesseractEngine()


def make_image(lines: list[str], turned_by: int = 0) -> bytes:
    page = pypdfium2.PdfDocument(build_pdf([lines]))[0]
    image = page.render(scale=DPI / 72, grayscale=True).to_pil().rotate(turned_by, expand=True)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


@pytest.mark.parametrize("turned_by", [0, 90, 180, 270])
def test_reads_lines_whichever_way_the_page_is_turned(engine: OcrEngine, turned_by: int) -> None:
    lines = engine.read_lines(make_image(LINES * 3, turned_by), DPI)

    assert [line.text for line in lines] == LINES * 3
    # The first line is written 72 points below the top edge, the next ones 14 points apart.
    assert [line.top for line in lines] == pytest.approx(
        [62 + 14 * index for index in range(9)], abs=4
    )


def test_blank_page_has_no_lines_and_is_not_an_error(engine: OcrEngine) -> None:
    assert engine.read_lines(make_image([]), DPI) == []


@pytest.mark.parametrize("content", [b"", b"/etc/hostname", make_image(LINES)[:300]])
def test_input_that_is_not_an_image_is_an_error(engine: OcrEngine, content: bytes) -> None:
    with pytest.raises(OcrError):
        engine.read_lines(content, DPI)


@pytest.mark.parametrize(
    "outcome",
    [
        subprocess.TimeoutExpired("tesseract", 120),
        FileNotFoundError(),
        subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"Error during processing."),
    ],
    ids=["too slow", "not installed", "failed"],
)
def test_failure_is_an_error_not_an_empty_page(
    engine: OcrEngine,
    monkeypatch: pytest.MonkeyPatch,
    outcome: Exception | subprocess.CompletedProcess[bytes],
) -> None:
    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(OcrError):
        engine.read_lines(make_image(LINES), DPI)


def test_wrong_letter_is_corrected_in_the_result() -> None:
    header = "level page_num block_num par_num line_num word_num left top width height conf text"
    rows = [
        "4 1 1 1 1 0 300 600 500 40 -1 ",
        "5 1 1 1 1 1 300 600 100 40 96 prava",
        "5 1 1 1 1 2 420 600 10 40 60 ı",
        "5 1 1 1 1 3 440 600 200 40 96 obaveze",
    ]
    tsv = "\n".join(row.replace(" ", "\t") for row in [header, *rows])

    assert lines_from_tsv(tsv, dpi=300) == [TextLine("prava i obaveze", top=144)]
