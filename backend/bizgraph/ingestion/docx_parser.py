"""DOCX parser: preserves heading hierarchy. Each RawSection covers the
body text/table rows under one heading (at any level) up until the next
heading of any level, with location.heading_path recording the full
breadcrumb (e.g. ["Leadership"], ["Teams", "Platform Team"]).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document as DocxDocument

from bizgraph.ingestion.base import RawSection


def _heading_level(style_name: str) -> int | None:
    if style_name == "Title":
        return 0
    if style_name.startswith("Heading "):
        try:
            return int(style_name.removeprefix("Heading ").strip())
        except ValueError:
            return None
    return None


def parse(path: Path) -> list[RawSection]:
    doc = DocxDocument(str(path))
    sections: list[RawSection] = []
    heading_stack: list[str] = []
    current_text: list[str] = []

    def flush() -> None:
        text = "\n\n".join(t for t in current_text if t.strip())
        if text.strip():
            sections.append(
                RawSection(
                    text=text,
                    location={"heading_path": list(heading_stack)},
                    section_title=heading_stack[-1] if heading_stack else None,
                )
            )
        current_text.clear()

    # Walk block items (paragraphs and tables) in document order.
    body = doc.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            para = next((p for p in doc.paragraphs if p._p is child), None)
            if para is None:
                continue
            level = _heading_level(para.style.name if para.style else "")
            text = para.text.strip()
            if level is not None and text:
                flush()
                heading_stack = heading_stack[:level] if level > 0 else []
                heading_stack.append(text)
            elif text:
                current_text.append(text)
        elif tag == "tbl":
            table = next((t for t in doc.tables if t._tbl is child), None)
            if table is None:
                continue
            rows_text = []
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    rows_text.append(" | ".join(cells))
            if rows_text:
                current_text.append("\n".join(rows_text))

    flush()
    return sections
