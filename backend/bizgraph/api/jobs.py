"""In-memory job registry for rebuild/update background tasks. A single-
user local tool doesn't need Celery/Redis — a process-lifetime dict is
enough, and jobs don't need to survive a server restart."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


@dataclass
class Job:
    id: str
    project_id: str
    status: JobStatus = JobStatus.PENDING
    docs_done: int = 0
    total_docs: int = 0
    current_filename: str | None = None
    errors: list[str] = field(default_factory=list)


_jobs: dict[str, Job] = {}
# Most recent job id per project — lets the frontend recover "is something
# still running" after a page reload/navigation, without having to remember
# the job id itself.
_latest_job_by_project: dict[str, str] = {}


def create_job(project_id: str, total_docs: int) -> Job:
    job = Job(id=str(uuid.uuid4()), project_id=project_id, total_docs=total_docs)
    _jobs[job.id] = job
    _latest_job_by_project[project_id] = job.id
    return job


def get_job(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def get_latest_job_for_project(project_id: str) -> Job | None:
    job_id = _latest_job_by_project.get(project_id)
    return _jobs.get(job_id) if job_id else None
