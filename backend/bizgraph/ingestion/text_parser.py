"""Parser for CSV, TXT, and Markdown — the three "already just text"
formats. CSV rows are rendered like the XLSX parser (header: value);
Markdown tracks `#`-heading hierarchy like the DOCX parser; TXT is
ingested as a single section.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from bizgraph.ingestion.base import RawSection
from bizgraph.ingestion.xlsx_parser import ROWS_PER_SECTION, _row_to_text

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def _parse_csv(path: Path) -> list[RawSection]:
    sections: list[RawSection] = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        try:
            headers = next(reader)
        except StopIteration:
            return []
        row_texts: list[str] = []
        row_num = 1
        batch_start = 2
        for row in reader:
            row_num += 1
            line = _row_to_text(headers, tuple(row))
            if not line:
                continue
            row_texts.append(line)
            if len(row_texts) >= ROWS_PER_SECTION:
                sections.append(
                    RawSection(
                        text="\n\n".join(row_texts),
                        location={"row_range": [batch_start, row_num]},
                        section_title=path.stem,
                    )
                )
                row_texts = []
                batch_start = row_num + 1
        if row_texts:
            sections.append(
                RawSection(
                    text="\n\n".join(row_texts),
                    location={"row_range": [batch_start, row_num]},
                    section_title=path.stem,
                )
            )
    return sections


def _parse_markdown(path: Path) -> list[RawSection]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    sections: list[RawSection] = []
    heading_stack: list[str] = []
    current: list[str] = []

    def flush() -> None:
        body = "\n".join(current).strip()
        if body:
            sections.append(
                RawSection(
                    text=body,
                    location={"heading_path": list(heading_stack)},
                    section_title=heading_stack[-1] if heading_stack else path.stem,
                )
            )
        current.clear()

    for line in lines:
        m = _MD_HEADING.match(line)
        if m:
            flush()
            level = len(m.group(1))
            heading_stack = heading_stack[: level - 1]
            heading_stack.append(m.group(2).strip())
        else:
            current.append(line)
    flush()
    return sections


def _parse_txt(path: Path) -> list[RawSection]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    return [RawSection(text=text, location={}, section_title=path.stem)]


def parse(path: Path) -> list[RawSection]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _parse_csv(path)
    if suffix == ".md":
        return _parse_markdown(path)
    return _parse_txt(path)
