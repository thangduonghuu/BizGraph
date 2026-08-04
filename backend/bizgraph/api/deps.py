"""Shared FastAPI dependencies."""

from __future__ import annotations

from fastapi import HTTPException

from bizgraph.project import Project, ProjectNotFound, get_project


async def get_project_or_404(project_id: str) -> Project:
    try:
        return get_project(project_id)
    except ProjectNotFound:
        raise HTTPException(404, f"No such project: {project_id}") from None
