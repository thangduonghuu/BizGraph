"""Document manifest: tracks every ingested file's identity (doc_id),
content hash, and processing status, scoped to one Project. This is what
makes incremental updates and stable provenance both possible — doc_id is
decoupled from both filename and content, so a file can be edited and
re-uploaded under the same name without orphaning its old chunks/extractions.
"""

from __future__ import annotations

import hashlib
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import orjson

from bizgraph.ingestion import docx_parser, pdf_parser, pptx_parser, text_parser, xlsx_parser
from bizgraph.ingestion.base import chunk_sections
from bizgraph.project import Project

DOC_TYPE_BY_EXT = {
    ".pdf": "pdf",
    ".pptx": "pptx",
    ".xlsx": "xlsx",
    ".xlsm": "xlsx",
    ".docx": "docx",
    ".csv": "csv",
    ".txt": "txt",
    ".md": "md",
}

PARSER_BY_DOC_TYPE = {
    "pdf": pdf_parser,
    "pptx": pptx_parser,
    "xlsx": xlsx_parser,
    "docx": docx_parser,
    "csv": text_parser,
    "txt": text_parser,
    "md": text_parser,
}


class UnsupportedFileType(ValueError):
    pass


@dataclass
class DocRecord:
    doc_id: str
    filename: str
    doc_type: str
    content_hash: str
    last_processed_hash: str | None = None
    status: str = "uploaded"  # uploaded|parsed|extracting|extracted|error
    error: str | None = None
    uploaded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    chunk_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def is_stale(self) -> bool:
        return (
            self.last_processed_hash is None
            or self.content_hash != self.last_processed_hash
            or self.status == "error"
        )


def doc_type_for(path: Path) -> str:
    doc_type = DOC_TYPE_BY_EXT.get(path.suffix.lower())
    if doc_type is None:
        raise UnsupportedFileType(f"Unsupported file type: {path.suffix}")
    return doc_type


def compute_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return f"sha256:{h.hexdigest()}"


def load_manifest(project: Project) -> dict[str, DocRecord]:
    if not project.manifest_path.exists():
        return {}
    raw = orjson.loads(project.manifest_path.read_bytes())
    return {doc_id: DocRecord(**rec) for doc_id, rec in raw.get("documents", {}).items()}


def save_manifest(project: Project, documents: dict[str, DocRecord]) -> None:
    project.ensure_dirs()
    payload = {"version": 1, "documents": {k: v.to_dict() for k, v in documents.items()}}
    tmp = project.manifest_path.with_suffix(".json.tmp")
    tmp.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
    tmp.replace(project.manifest_path)


def find_doc_id_by_filename(documents: dict[str, DocRecord], filename: str) -> str | None:
    for doc_id, rec in documents.items():
        if rec.filename == filename:
            return doc_id
    return None


def ingest_file(project: Project, source_path: Path, *, original_filename: str | None = None) -> DocRecord:
    """Parse + chunk one file, storing its original bytes under
    <project>/uploads/<doc_id>/ and its chunks under <project>/chunks/<doc_id>.json,
    then update (and persist) the project's manifest. Re-ingesting the same
    filename reuses its existing doc_id so provenance/history isn't orphaned.
    """
    project.ensure_dirs()
    filename = original_filename or source_path.name
    doc_type = doc_type_for(Path(filename))
    content_hash = compute_hash(source_path)

    documents = load_manifest(project)
    existing_id = find_doc_id_by_filename(documents, filename)
    doc_id = existing_id or str(uuid.uuid4())

    upload_dir = project.uploads_dir / doc_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    # Keep the original filename (not a generic "original.<ext>") so parsers
    # that fall back to path.stem for a section title (CSV/TXT) show
    # something meaningful rather than a placeholder.
    stored_path = upload_dir / filename
    if source_path.resolve() != stored_path.resolve():
        shutil.copyfile(source_path, stored_path)

    record = documents.get(doc_id) or DocRecord(
        doc_id=doc_id, filename=filename, doc_type=doc_type, content_hash=content_hash
    )
    record.content_hash = content_hash
    record.doc_type = doc_type

    try:
        parser = PARSER_BY_DOC_TYPE[doc_type]
        sections = parser.parse(stored_path)
        chunks = chunk_sections(
            sections, doc_id=doc_id, doc_type=doc_type, source_file=filename
        )
        project.chunks_dir.mkdir(parents=True, exist_ok=True)
        chunk_path = project.chunks_dir / f"{doc_id}.json"
        chunk_path.write_bytes(
            orjson.dumps([c.to_dict() for c in chunks], option=orjson.OPT_INDENT_2)
        )
        record.status = "parsed"
        record.error = None
        record.chunk_count = len(chunks)
    except Exception as exc:  # noqa: BLE001 — one bad file must not crash the batch
        record.status = "error"
        record.error = str(exc)

    documents[doc_id] = record
    save_manifest(project, documents)
    return record


def refresh_hash(project: Project, doc_id: str) -> DocRecord | None:
    """Recompute a document's content_hash from its stored original bytes
    WITHOUT re-parsing — cheap enough to run for every document so
    `update` can determine the stale set before paying the parsing cost
    only for documents that actually changed."""
    documents = load_manifest(project)
    rec = documents.get(doc_id)
    if rec is None:
        return None
    stored_path = project.uploads_dir / doc_id / rec.filename
    if not stored_path.exists():
        return rec
    rec.content_hash = compute_hash(stored_path)
    documents[doc_id] = rec
    save_manifest(project, documents)
    return rec


def stale_doc_ids(project: Project, documents: dict[str, DocRecord] | None = None) -> list[str]:
    documents = documents if documents is not None else load_manifest(project)
    return [doc_id for doc_id, rec in documents.items() if rec.is_stale]


def mark_processed(project: Project, doc_id: str, *, success: bool, error: str | None = None) -> None:
    documents = load_manifest(project)
    rec = documents.get(doc_id)
    if rec is None:
        return
    if success:
        rec.last_processed_hash = rec.content_hash
        rec.status = "extracted"
        rec.error = None
    else:
        rec.status = "error"
        rec.error = error
    documents[doc_id] = rec
    save_manifest(project, documents)
