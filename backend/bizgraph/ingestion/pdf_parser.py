"""PDF parser: one RawSection per page. Pages with an embedded text layer
extract directly via PyMuPDF; pages with no extractable text (scanned/
image-only) are rendered to an image and OCR'd via pytesseract, so scanned
PDFs still produce content instead of being silently skipped. OCR degrades
gracefully to the pre-OCR skip behavior if the `tesseract` binary isn't
installed on the host.
"""

from __future__ import annotations

import logging
from pathlib import Path

import fitz  # PyMuPDF

from bizgraph.config import OCR_DPI, OCR_ENABLED, OCR_LANGUAGES
from bizgraph.ingestion.base import RawSection

logger = logging.getLogger(__name__)

_ocr_available: bool | None = None


def _tesseract_available() -> bool:
    global _ocr_available
    if _ocr_available is None:
        try:
            import pytesseract

            pytesseract.get_tesseract_version()
            _ocr_available = True
        except Exception:
            _ocr_available = False
            logger.warning(
                "OCR is enabled but the tesseract binary was not found — "
                "scanned/image-only PDF pages will be skipped. Install "
                "tesseract-ocr (e.g. `brew install tesseract` or "
                "`apt-get install tesseract-ocr`) to enable it."
            )
    return _ocr_available


def _ocr_page(page: fitz.Page) -> str:
    import pytesseract
    from PIL import Image

    pix = page.get_pixmap(dpi=OCR_DPI)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return pytesseract.image_to_string(image, lang=OCR_LANGUAGES).strip()


def parse(path: Path) -> list[RawSection]:
    sections: list[RawSection] = []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc):
            text = page.get_text("text").strip()
            used_ocr = False
            if not text and OCR_ENABLED and _tesseract_available():
                text = _ocr_page(page)
                used_ocr = bool(text)
            if not text:
                continue
            location = {"page": i + 1}
            if used_ocr:
                location["ocr"] = True
            sections.append(
                RawSection(
                    text=text,
                    location=location,
                    section_title=f"Page {i + 1}" + (" (OCR)" if used_ocr else ""),
                )
            )
    return sections
