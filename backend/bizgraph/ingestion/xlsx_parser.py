"""XLSX parser: each sheet is treated as a mini-document (per spec 4.1).
Rows are rendered as `header: value` lines (one row per paragraph so the
base chunker's paragraph-based packing groups a natural number of rows per
chunk) and batched into RawSections of ROWS_PER_SECTION rows so a single
section's location metadata (row_range) stays precise and small.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl

from bizgraph.ingestion.base import RawSection

ROWS_PER_SECTION = 40


def _row_to_text(headers: list[str], row: tuple) -> str:
    parts = []
    for header, value in zip(headers, row):
        if value is None or str(value).strip() == "":
            continue
        parts.append(f"{header}: {value}")
    return " | ".join(parts)


def parse(path: Path) -> list[RawSection]:
    sections: list[RawSection] = []
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    for sheet in wb.worksheets:
        rows_iter = sheet.iter_rows(values_only=True)
        try:
            header_row = next(rows_iter)
        except StopIteration:
            continue
        headers = [str(h) if h is not None else f"col{i}" for i, h in enumerate(header_row)]

        row_texts: list[str] = []
        row_num = 1  # header consumed row 1
        batch_start = 2
        for row in rows_iter:
            row_num += 1
            line = _row_to_text(headers, row)
            if not line:
                continue
            row_texts.append(line)
            if len(row_texts) >= ROWS_PER_SECTION:
                sections.append(
                    RawSection(
                        text="\n\n".join(row_texts),
                        location={"sheet": sheet.title, "row_range": [batch_start, row_num]},
                        section_title=sheet.title,
                    )
                )
                row_texts = []
                batch_start = row_num + 1
        if row_texts:
            sections.append(
                RawSection(
                    text="\n\n".join(row_texts),
                    location={"sheet": sheet.title, "row_range": [batch_start, row_num]},
                    section_title=sheet.title,
                )
            )
    wb.close()
    return sections
