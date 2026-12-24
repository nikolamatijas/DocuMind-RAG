"""The one place that chooses tools and reads their settings."""

from django.conf import settings

from documind.rag.reading.adapters.pdfium_renderer import PdfiumRenderer
from documind.rag.reading.adapters.pdfplumber_reader import PdfplumberReader
from documind.rag.reading.adapters.tesseract_engine import TesseractEngine
from documind.rag.reading.service import DocumentReader


def build_document_reader() -> DocumentReader:
    return DocumentReader(
        pdf_reader=PdfplumberReader(),
        page_renderer=PdfiumRenderer(),
        ocr_engine=TesseractEngine(),
        ocr_dpi=settings.OCR_DPI,
        ocr_parallel_pages=settings.OCR_PARALLEL_PAGES,
    )
