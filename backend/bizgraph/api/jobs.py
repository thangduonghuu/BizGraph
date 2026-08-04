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
    status: JobStatus = JobStatus.PENDING
    docs_done: int = 0
    total_docs: int = 0
    errors: list[str] = field(default_factory=list)


_jobs: dict[str, Job] = {}


def create_job(total_docs: int) -> Job:
    job = Job(id=str(uuid.uuid4()), total_docs=total_docs)
    _jobs[job.id] = job
    return job


def get_job(job_id: str) -> Job | None:
    return _jobs.get(job_id)
