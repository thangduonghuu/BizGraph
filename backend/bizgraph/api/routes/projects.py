"""Project CRUD — create/list/get/rename/reconfigure/delete."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from bizgraph.api.deps import get_project_or_404
from bizgraph.project import Project, ProjectNotFound, create_project, delete_project, load_projects, update_project

router = APIRouter(prefix="/projects")


class CreateProjectRequest(BaseModel):
    name: str
    provider: Literal["ollama", "anthropic"] = "ollama"
    extract_model: str | None = None
    chat_model: str | None = None
    embed_model: str | None = None
    anthropic_model: str | None = None


class UpdateProjectRequest(BaseModel):
    name: str | None = None
    provider: Literal["ollama", "anthropic"] | None = None
    extract_model: str | None = None
    chat_model: str | None = None
    embed_model: str | None = None
    anthropic_model: str | None = None


@router.get("")
async def list_projects() -> list[dict]:
    return [p.to_dict() for p in load_projects().values()]


@router.post("")
async def create_project_route(req: CreateProjectRequest) -> dict:
    if not req.name.strip():
        raise HTTPException(400, "Project name is required")
    project = create_project(
        req.name.strip(),
        provider=req.provider,
        extract_model=req.extract_model,
        chat_model=req.chat_model,
        embed_model=req.embed_model,
        anthropic_model=req.anthropic_model,
    )
    return project.to_dict()


@router.get("/{project_id}")
async def get_project_route(project: Project = Depends(get_project_or_404)) -> dict:
    return project.to_dict()


@router.patch("/{project_id}")
async def update_project_route(project_id: str, req: UpdateProjectRequest) -> dict:
    changes = {k: v for k, v in req.model_dump().items() if v is not None}
    if "name" in changes and not changes["name"].strip():
        raise HTTPException(400, "Project name cannot be empty")
    try:
        updated = update_project(project_id, **changes)
    except ProjectNotFound:
        raise HTTPException(404, f"No such project: {project_id}") from None
    return updated.to_dict()


@router.delete("/{project_id}")
async def delete_project_route(project: Project = Depends(get_project_or_404)) -> dict:
    delete_project(project.id)
    return {"deleted": project.id}
