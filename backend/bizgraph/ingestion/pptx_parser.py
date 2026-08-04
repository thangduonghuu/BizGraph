"""PPTX parser: one RawSection per slide, combining all shape text frames
in reading order plus speaker notes (kept in the same section — notes
often carry the actual explanatory content a slide's bullets don't).
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation

from bizgraph.ingestion.base import RawSection


def parse(path: Path) -> list[RawSection]:
    sections: list[RawSection] = []
    prs = Presentation(str(path))
    for i, slide in enumerate(prs.slides):
        parts: list[str] = []
        title = None
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            text = shape.text_frame.text.strip()
            if not text:
                continue
            if shape == getattr(slide.shapes, "title", None) and title is None:
                title = text
            parts.append(text)
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[Speaker notes] {notes}")
        text = "\n\n".join(parts).strip()
        if not text:
            continue
        sections.append(
            RawSection(
                text=text,
                location={"slide": i + 1},
                section_title=title or f"Slide {i + 1}",
            )
        )
    return sections
