"""PDF parser: one RawSection per page. No OCR fallback in v1 (scanned/
image-only pages yield an empty-text section and are skipped) — OCR is an
explicitly deferred non-goal per the spec.
"""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF

from bizgraph.ingestion.base import RawSection


def parse(path: Path) -> list[RawSection]:
    sections: list[RawSection] = []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc):
            text = page.get_text("text").strip()
            if not text:
                continue
            sections.append(
                RawSection(
                    text=text,
                    location={"page": i + 1},
                    section_title=f"Page {i + 1}",
                )
            )
    return sections
