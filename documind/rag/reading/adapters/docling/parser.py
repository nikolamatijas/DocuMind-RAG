"""Document reading with Docling, which runs as a separate service."""

import logging

import httpx

from documind.rag.reading.adapters.docling.pages import Json, read_pages
from documind.rag.reading.adapters.docling.scan_rotation import turn_scans_upright
from documind.rag.reading.errors import DocumentReadError
from documind.rag.reading.page import Page

logger = logging.getLogger(__name__)

# In seconds. Reading waits a little longer than the service itself does, which is set
# in compose.yaml, so that the service is the one to report that it took too long.
_TIMEOUT = httpx.Timeout(10, read=1860)
# Only for a connection that cannot be made. A document that failed would fail again.
_CONNECTION_RETRIES = 2

_OPTIONS = {
    "from_formats": "pdf",
    "to_formats": "json",
    "ocr_preset": "rapidocr",
    "include_images": "false",
    # Without this every heading has the level 1.
    "do_pdf_heading_hierarchy": "true",
}


class DoclingParser:
    """Implements DocumentParser."""

    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            timeout=_TIMEOUT,
            transport=transport or httpx.HTTPTransport(retries=_CONNECTION_RETRIES),
        )

    def parse(self, content: bytes) -> list[Page]:
        upright = turn_scans_upright(content)
        document = self._convert(upright)
        return read_pages(document)

    def tool_version(self) -> str:
        """Return the version of Docling, because another one can read a document differently."""
        versions = self._send(self._client.build_request("GET", "/version"))
        return f"docling {versions['docling']}"

    def _convert(self, content: bytes) -> Json:
        """Return the document as Docling describes it. Raise if any page is missing from it."""
        # The real name of the document is not sent, so that it does not end up in logs.
        files = {"files": ("document.pdf", content, "application/pdf")}
        result = self._send(
            self._client.build_request("POST", "/v1/convert/file", files=files, data=_OPTIONS)
        )
        # A failed document also comes with HTTP 200, and one with a lost page is "partial".
        if result["status"] != "success":
            page_numbers = [error["page_no"] for error in result["errors"] if error["page_no"]]
            raise DocumentReadError(
                f"Docling ended with status {result['status']}.",
                page_numbers[0] if page_numbers else None,
            )
        document = result["document"]["json_content"]
        logger.info(
            "Docling pages=%d seconds=%.1f", len(document["pages"]), result["processing_time"]
        )
        return document

    def _send(self, request: httpx.Request) -> Json:
        try:
            response = self._client.send(request)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise DocumentReadError(
                f"Docling answered with HTTP {error.response.status_code}."
            ) from error
        except httpx.HTTPError as error:
            raise DocumentReadError(
                f"Docling cannot be reached: {type(error).__name__}."
            ) from error
        return response.json()
