"""Common Document -> Section -> Chunk model shared by every format parser.

Each format parser (pdf/pptx/xlsx/docx/text) only needs to produce a flat
list of RawSection objects; chunk_sections() below handles token-aware
splitting with overlap so parsers stay format-specific and dumb.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from bizgraph.config import CHUNK_OVERLAP_TOKENS, CHUNK_TARGET_TOKENS


@dataclass
class RawSection:
    """One logical unit of a source document before chunking: a PDF page,
    a slide (+ its notes), a sheet range, a heading-delimited block, etc.
    """

    text: str
    location: dict[str, Any]
    section_title: str | None = None


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    doc_type: str
    source_file: str
    location: dict[str, Any]
    section_title: str | None
    order: int
    text: str
    token_count: int
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "doc_type": self.doc_type,
            "source_file": self.source_file,
            "location": self.location,
            "section_title": self.section_title,
            "order": self.order,
            "text": self.text,
            "token_count": self.token_count,
            "created_at": self.created_at,
        }


def estimate_tokens(text: str) -> int:
    """Cheap token estimate (~4 chars/token in English prose) — good enough
    for chunk sizing without pulling in a tokenizer dependency."""
    return max(1, len(text) // 4)


_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


def _split_oversized(text: str, target_tokens: int) -> list[str]:
    """Hard-wrap a single paragraph/block that's still too big after
    paragraph splitting, breaking on sentence boundaries where possible."""
    target_chars = target_tokens * 4
    if len(text) <= target_chars:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    parts: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) + 1 > target_chars:
            parts.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        parts.append(current)
    # Sentence splitting failed to shrink it (one giant sentence/table row) —
    # fall back to a raw character hard-wrap so we never emit an oversized chunk.
    final: list[str] = []
    for part in parts:
        if len(part) <= target_chars:
            final.append(part)
        else:
            final.extend(part[i : i + target_chars] for i in range(0, len(part), target_chars))
    return final


def chunk_sections(
    sections: list[RawSection],
    *,
    doc_id: str,
    doc_type: str,
    source_file: str,
    target_tokens: int = CHUNK_TARGET_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> list[Chunk]:
    """Greedily pack paragraph-level blocks within each RawSection up to
    ~target_tokens, carrying a small text overlap into the next chunk so
    entities/relationships that straddle a boundary aren't lost. A section
    boundary (heading/slide/sheet) always starts a fresh chunk — sections
    are never merged together, since their `location` metadata differs.
    """
    chunks: list[Chunk] = []
    order = 0
    target_chars = target_tokens * 4
    overlap_chars = overlap_tokens * 4

    for section in sections:
        blocks = [b.strip() for b in _PARAGRAPH_SPLIT.split(section.text) if b.strip()]
        if not blocks:
            continue
        expanded: list[str] = []
        for block in blocks:
            expanded.extend(_split_oversized(block, target_tokens))
        blocks = expanded

        current = ""
        for block in blocks:
            candidate = f"{current}\n\n{block}" if current else block
            if len(candidate) > target_chars and current:
                chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}_c{order:04d}",
                        doc_id=doc_id,
                        doc_type=doc_type,
                        source_file=source_file,
                        location=section.location,
                        section_title=section.section_title,
                        order=order,
                        text=current,
                        token_count=estimate_tokens(current),
                    )
                )
                order += 1
                overlap_tail = current[-overlap_chars:] if overlap_chars else ""
                current = f"{overlap_tail}\n\n{block}".strip() if overlap_tail else block
            else:
                current = candidate

        if current:
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}_c{order:04d}",
                    doc_id=doc_id,
                    doc_type=doc_type,
                    source_file=source_file,
                    location=section.location,
                    section_title=section.section_title,
                    order=order,
                    text=current,
                    token_count=estimate_tokens(current),
                )
            )
            order += 1

    return chunks
