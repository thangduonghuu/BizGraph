import fitz
import pytest

from bizgraph.ingestion import pdf_parser


def _make_text_pdf(path, text: str) -> None:
    doc = fitz.open()
    page = doc.new_page(width=600, height=300)
    page.insert_text((50, 100), text, fontsize=24)
    doc.save(path)


def _make_scanned_pdf(path, text: str) -> None:
    """A page with no text layer at all — the rendered text is baked into
    an image, matching what a real scanned PDF looks like to PyMuPDF."""
    src = fitz.open()
    p = src.new_page(width=600, height=300)
    p.insert_text((50, 100), text, fontsize=24)
    img_bytes = src[0].get_pixmap(dpi=200).tobytes("png")

    scanned = fitz.open()
    page = scanned.new_page(width=600, height=300)
    page.insert_image(page.rect, stream=img_bytes)
    scanned.save(path)


@pytest.fixture(autouse=True)
def _reset_ocr_probe():
    pdf_parser._ocr_available = None
    yield
    pdf_parser._ocr_available = None


def test_text_layer_pdf_extracts_directly_without_ocr(tmp_path):
    path = tmp_path / "normal.pdf"
    _make_text_pdf(path, "Normal text-layer page.")

    sections = pdf_parser.parse(path)

    assert len(sections) == 1
    assert sections[0].text == "Normal text-layer page."
    assert sections[0].location == {"page": 1}
    assert sections[0].section_title == "Page 1"


def test_scanned_pdf_falls_back_to_ocr(tmp_path):
    path = tmp_path / "scanned.pdf"
    _make_scanned_pdf(path, "Acme Corp acquired Wayne Enterprises in 2024.")

    sections = pdf_parser.parse(path)

    assert len(sections) == 1
    assert "Acme Corp acquired Wayne Enterprises in 2024." in sections[0].text
    assert sections[0].location == {"page": 1, "ocr": True}
    assert sections[0].section_title == "Page 1 (OCR)"


def test_scanned_pdf_skipped_when_ocr_unavailable(tmp_path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    _make_scanned_pdf(path, "Some scanned text.")
    pdf_parser._ocr_available = False

    sections = pdf_parser.parse(path)

    assert sections == []


def test_scanned_pdf_skipped_when_ocr_disabled(tmp_path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    _make_scanned_pdf(path, "Some scanned text.")
    monkeypatch.setattr(pdf_parser, "OCR_ENABLED", False)

    sections = pdf_parser.parse(path)

    assert sections == []
