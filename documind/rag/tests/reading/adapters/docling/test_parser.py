"""Docling itself is not called: its answers are prepared here."""

from collections.abc import Callable

import httpx
import pypdfium2
import pytest

from documind.rag.reading.adapters.docling.parser import DoclingParser
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.page import Page
from documind.rag.tests.reading.pdf_factory import build_pdf, make_scan

# What is in it does not matter, because the answers are prepared.
PDF = build_pdf([["Books are returned within 21 days.", "Guests may borrow them too."]])
ANSWER = {
    "status": "success",
    "errors": [],
    "processing_time": 0.1,
    "document": {
        "json_content": {"pages": {"1": {"size": {"height": 800}}}, "body": {"children": []}}
    },
}


def make_parser(respond: Callable[[httpx.Request], httpx.Response]) -> DoclingParser:
    return DoclingParser("http://docling.invalid", transport=httpx.MockTransport(respond))


def test_pages_come_from_the_answer() -> None:
    parser = make_parser(lambda request: httpx.Response(200, json=ANSWER))

    assert parser.parse(PDF) == [Page(number=1, blocks=(), broken_character_share=0)]


def test_tool_version_comes_from_the_service() -> None:
    versions = {"docling-serve": "1.0.0", "docling": "2.0.0"}
    parser = make_parser(lambda request: httpx.Response(200, json=versions))

    assert parser.tool_version() == "docling 2.0.0"


def test_document_is_sent_without_its_name() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=ANSWER)

    make_parser(respond).parse(PDF)

    assert requests[0].url == "http://docling.invalid/v1/convert/file"
    assert PDF in requests[0].content
    assert b'filename="document.pdf"' in requests[0].content


def test_turned_scan_is_sent_upright() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=ANSWER)

    make_parser(respond).parse(make_scan(["Books are returned within 21 days."] * 5, turned_by=90))

    sent = requests[0].content
    sent_pdf = pypdfium2.PdfDocument(sent[sent.index(b"%PDF") :])
    assert sent_pdf[0].get_rotation() == 90


@pytest.mark.parametrize("status", ["failure", "partial_success", "skipped"])
def test_document_that_is_not_read_in_full_is_an_error(status: str) -> None:
    result = ANSWER | {"status": status, "errors": [{"page_no": None}, {"page_no": 3}]}

    with pytest.raises(DocumentReadError, match=r"^Page 3: ") as caught:
        make_parser(lambda request: httpx.Response(200, json=result)).parse(PDF)

    assert caught.value.page_number == 3


def test_failure_without_a_page_is_an_error_for_the_whole_document() -> None:
    result = ANSWER | {"status": "failure", "errors": [{"page_no": None}]}

    with pytest.raises(DocumentReadError) as caught:
        make_parser(lambda request: httpx.Response(200, json=result)).parse(PDF)

    assert caught.value.page_number is None


def test_error_answer_from_the_service_is_an_error() -> None:
    parser = make_parser(lambda request: httpx.Response(504))

    with pytest.raises(DocumentReadError, match="HTTP 504"):
        parser.parse(PDF)


@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ReadTimeout])
def test_service_that_does_not_answer_is_an_error(failure: type[httpx.RequestError]) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise failure("no answer")

    with pytest.raises(DocumentReadError, match=failure.__name__):
        make_parser(respond).parse(PDF)
