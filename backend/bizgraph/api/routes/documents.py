"""Upload/list/delete/rebuild/update endpoints, nested under
/api/projects/{project_id}/. Rebuild/update reuse the exact same
bizgraph.ingestion/extraction/graph functions the CLI calls — no
duplicated pipeline logic between CLI and API."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

from bizgraph.api.deps import get_project_or_404
from bizgraph.api.jobs import Job, JobStatus, create_job, get_job, get_latest_job_for_project
from bizgraph.ingestion import manifest as manifest_mod
from bizgraph.project import Project

router = APIRouter(prefix="/projects/{project_id}")


@router.post("/documents")
async def upload_document(file: UploadFile = File(...), project: Project = Depends(get_project_or_404)) -> dict:
    suffix = Path(file.filename).suffix.lower()
    if suffix not in manifest_mod.DOC_TYPE_BY_EXT:
        raise HTTPException(400, f"Unsupported file type: {suffix}")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)

    try:
        record = manifest_mod.ingest_file(project, tmp_path, original_filename=file.filename)
    finally:
        tmp_path.unlink(missing_ok=True)

    if record.status == "error":
        raise HTTPException(422, f"Failed to parse {file.filename}: {record.error}")
    return record.to_dict()


@router.get("/documents")
async def list_documents(project: Project = Depends(get_project_or_404)) -> list[dict]:
    documents = manifest_mod.load_manifest(project)
    return [{**rec.to_dict(), "is_stale": rec.is_stale} for rec in documents.values()]


@router.get("/documents/{doc_id}")
async def get_document(doc_id: str, project: Project = Depends(get_project_or_404)) -> dict:
    documents = manifest_mod.load_manifest(project)
    rec = documents.get(doc_id)
    if rec is None:
        raise HTTPException(404, "Document not found")
    return {**rec.to_dict(), "is_stale": rec.is_stale}


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, project: Project = Depends(get_project_or_404)) -> dict:
    documents = manifest_mod.load_manifest(project)
    if doc_id not in documents:
        raise HTTPException(404, "Document not found")
    del documents[doc_id]
    manifest_mod.save_manifest(project, documents)

    upload_dir = project.uploads_dir / doc_id
    if upload_dir.exists():
        shutil.rmtree(upload_dir)
    (project.chunks_dir / f"{doc_id}.json").unlink(missing_ok=True)
    (project.extractions_dir / f"{doc_id}.json").unlink(missing_ok=True)
    return {"deleted": doc_id}


def _run_rebuild_job(project: Project, job: Job, doc_ids: list[str], model: str | None) -> None:
    from bizgraph.extraction.extractor import extract_document
    from bizgraph.graph.builder import build_graph

    job.status = JobStatus.RUNNING
    try:
        for doc_id in doc_ids:
            documents = manifest_mod.load_manifest(project)
            rec = documents.get(doc_id)
            if rec is None:
                continue
            job.current_filename = rec.filename
            source = project.uploads_dir / doc_id / rec.filename
            try:
                manifest_mod.ingest_file(project, source, original_filename=rec.filename)
                extract_document(project, doc_id, model=model)
            except Exception as exc:  # noqa: BLE001 — one bad doc must not abort the job
                job.errors.append(f"{rec.filename}: {exc}")
            job.docs_done += 1
        job.current_filename = None
        build_graph(project)
        job.status = JobStatus.DONE
    except Exception as exc:  # noqa: BLE001
        job.status = JobStatus.ERROR
        job.errors.append(str(exc))


@router.post("/rebuild")
async def rebuild(
    background_tasks: BackgroundTasks, model: str | None = None, project: Project = Depends(get_project_or_404)
) -> dict:
    documents = manifest_mod.load_manifest(project)
    doc_ids = list(documents.keys())
    job = create_job(project.id, total_docs=len(doc_ids))
    background_tasks.add_task(_run_rebuild_job, project, job, doc_ids, model)
    return {"job_id": job.id}


@router.post("/update")
async def update(
    background_tasks: BackgroundTasks, model: str | None = None, project: Project = Depends(get_project_or_404)
) -> dict:
    documents = manifest_mod.load_manifest(project)
    for doc_id in documents:
        manifest_mod.refresh_hash(project, doc_id)
    stale_ids = manifest_mod.stale_doc_ids(project)
    job = create_job(project.id, total_docs=len(stale_ids))
    background_tasks.add_task(_run_rebuild_job, project, job, stale_ids, model)
    return {"job_id": job.id}


def _job_to_dict(job: Job) -> dict:
    return {
        "job_id": job.id,
        "status": job.status.value,
        "progress": {
            "docs_done": job.docs_done,
            "total_docs": job.total_docs,
            "current_filename": job.current_filename,
            "errors": job.errors,
        },
    }


@router.get("/jobs/current")
async def current_job(project: Project = Depends(get_project_or_404)) -> dict | None:
    """The most recently triggered rebuild/update job for this project, if
    any — lets the frontend show "AI is still working" after a page
    reload/navigation, without having to remember a job id client-side."""
    job = get_latest_job_for_project(project.id)
    return _job_to_dict(job) if job else None


@router.get("/jobs/{job_id}")
async def job_status(job_id: str, project: Project = Depends(get_project_or_404)) -> dict:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return _job_to_dict(job)
