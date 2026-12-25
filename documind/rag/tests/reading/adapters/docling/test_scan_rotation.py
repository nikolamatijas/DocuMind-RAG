import subprocess
from io import BytesIO

import pypdfium2
import pytest

from documind.rag.reading.adapters.docling.scan_rotation import turn_scans_upright
from documind.rag.reading.errors import DocumentReadError
from documind.rag.tests.reading.pdf_factory import build_pdf, make_scan

LINES = ["Books are returned within 21 days.", "Guests may borrow them too."] * 5


def join(*documents: bytes) -> bytes:
    joined = pypdfium2.PdfDocument.new()
    for document in documents:
        joined.import_pages(pypdfium2.PdfDocument(document))
    output = BytesIO()
    joined.save(output)
    return output.getvalue()


def rotations_of(content: bytes) -> list[int]:
    return [page.get_rotation() for page in pypdfium2.PdfDocument(content)]


def test_only_turned_scans_are_marked_and_pages_keep_their_order() -> None:
    digital = build_pdf([LINES])
    content = join(
        digital,
        make_scan(LINES, turned_by=90),
        make_scan(LINES),
        make_scan(LINES, turned_by=180),
        make_scan(LINES, turned_by=270),
    )

    assert rotations_of(turn_scans_upright(content)) == [0, 90, 0, 180, 270]


def test_scan_that_is_already_marked_as_turned_stays_the_same() -> None:
    upright = turn_scans_upright(make_scan(LINES, turned_by=90))

    assert turn_scans_upright(upright) == upright


@pytest.mark.parametrize(
    "content",
    [build_pdf([LINES]), make_scan(LINES), build_pdf([[]]), make_scan(["The end."])],
    ids=["digital", "upright scan", "blank page", "too little text"],
)
def test_document_without_turned_scans_is_not_changed(content: bytes) -> None:
    assert turn_scans_upright(content) == content


def test_unreadable_file_is_an_error() -> None:
    with pytest.raises(DocumentReadError):
        turn_scans_upright(b"not a pdf")


@pytest.mark.parametrize(
    "outcome",
    [
        subprocess.TimeoutExpired("tesseract", 120),
        FileNotFoundError(),
        subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"Error during processing."),
    ],
    ids=["too slow", "not installed", "failed"],
)
def test_page_whose_angle_is_not_found_is_named(
    monkeypatch: pytest.MonkeyPatch, outcome: Exception | subprocess.CompletedProcess[bytes]
) -> None:
    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    content = join(build_pdf([LINES]), make_scan(LINES))
    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(DocumentReadError) as caught:
        turn_scans_upright(content)

    assert caught.value.page_number == 2
