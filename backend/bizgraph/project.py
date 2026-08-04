"""Multi-project support: each Project owns its own data/projects/<id>/
tree (uploads, chunks, extractions, manifest, graph.json, caches) and its
own LLM provider configuration. Every ingestion/extraction/graph/query
function takes a Project instead of reading global config paths, so
projects are fully isolated from each other.
"""

from __future__ import annotations

import shutil
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import orjson

from bizgraph import config

Provider = Literal["ollama", "anthropic"]


class ProjectNotFound(ValueError):
    pass


@dataclass
class Project:
    id: str
    name: str
    provider: Provider = "ollama"
    extract_model: str = field(default_factory=lambda: config.OLLAMA_EXTRACT_MODEL)
    chat_model: str = field(default_factory=lambda: config.OLLAMA_CHAT_MODEL)
    embed_model: str = field(default_factory=lambda: config.OLLAMA_EMBED_MODEL)
    anthropic_model: str = field(default_factory=lambda: config.ANTHROPIC_DEFAULT_MODEL)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # --- per-project paths, mirroring the old global config.* constants ---
    @property
    def dir(self) -> Path:
        return config.PROJECTS_ROOT / self.id

    @property
    def uploads_dir(self) -> Path:
        return self.dir / "uploads"

    @property
    def chunks_dir(self) -> Path:
        return self.dir / "chunks"

    @property
    def extractions_dir(self) -> Path:
        return self.dir / "extractions"

    @property
    def manifest_path(self) -> Path:
        return self.dir / "manifest.json"

    @property
    def graph_path(self) -> Path:
        return self.dir / "graph.json"

    @property
    def resolution_cache_path(self) -> Path:
        return self.dir / "resolution_cache.json"

    @property
    def embeddings_path(self) -> Path:
        return self.dir / "embeddings.json"

    def ensure_dirs(self) -> None:
        for d in (self.dir, self.uploads_dir, self.chunks_dir, self.extractions_dir):
            d.mkdir(parents=True, exist_ok=True)

    def active_model_for_chat(self) -> str:
        return self.anthropic_model if self.provider == "anthropic" else self.chat_model

    def active_model_for_extract(self) -> str:
        return self.anthropic_model if self.provider == "anthropic" else self.extract_model

    def to_dict(self) -> dict:
        return asdict(self)


def _load_registry_raw() -> dict[str, dict]:
    if not config.PROJECTS_REGISTRY_PATH.exists():
        return {}
    return orjson.loads(config.PROJECTS_REGISTRY_PATH.read_bytes()).get("projects", {})


def _save_registry_raw(projects: dict[str, dict]) -> None:
    config.ensure_data_dirs()
    payload = {"version": 1, "projects": projects}
    tmp = config.PROJECTS_REGISTRY_PATH.with_suffix(".json.tmp")
    tmp.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
    tmp.replace(config.PROJECTS_REGISTRY_PATH)


def _migrate_legacy_data_if_needed() -> None:
    """One-time migration: if this install predates multi-project support
    (a top-level data/graph.json exists) and no project registry exists
    yet, wrap the existing single-project data into a new project named
    "My First Project". Idempotent — does nothing once projects.json
    exists, regardless of which entry point (CLI or API) triggers it.
    """
    if config.PROJECTS_REGISTRY_PATH.exists():
        return
    if not config.LEGACY_GRAPH_PATH.exists() and not config.LEGACY_MANIFEST_PATH.exists():
        # Nothing to migrate — just create an empty registry so this check
        # is O(1) on every subsequent call.
        _save_registry_raw({})
        return

    config.ensure_data_dirs()
    new_id = str(uuid.uuid4())
    project = Project(id=new_id, name="My First Project", provider="ollama")
    project.ensure_dirs()

    legacy_moves = [
        (config.LEGACY_UPLOADS_DIR, project.uploads_dir),
        (config.LEGACY_CHUNKS_DIR, project.chunks_dir),
        (config.LEGACY_EXTRACTIONS_DIR, project.extractions_dir),
        (config.LEGACY_MANIFEST_PATH, project.manifest_path),
        (config.LEGACY_GRAPH_PATH, project.graph_path),
        (config.LEGACY_RESOLUTION_CACHE_PATH, project.resolution_cache_path),
        (config.LEGACY_EMBEDDINGS_PATH, project.embeddings_path),
    ]
    for src, dst in legacy_moves:
        if not src.exists():
            continue
        if dst.exists():
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        shutil.move(str(src), str(dst))

    _save_registry_raw({new_id: project.to_dict()})


def load_projects() -> dict[str, Project]:
    _migrate_legacy_data_if_needed()
    raw = _load_registry_raw()
    return {pid: Project(**rec) for pid, rec in raw.items()}


def save_projects(projects: dict[str, Project]) -> None:
    _save_registry_raw({pid: p.to_dict() for pid, p in projects.items()})


def create_project(
    name: str,
    *,
    provider: Provider = "ollama",
    extract_model: str | None = None,
    chat_model: str | None = None,
    embed_model: str | None = None,
    anthropic_model: str | None = None,
) -> Project:
    projects = load_projects()
    project = Project(
        id=str(uuid.uuid4()),
        name=name,
        provider=provider,
        extract_model=extract_model or config.OLLAMA_EXTRACT_MODEL,
        chat_model=chat_model or config.OLLAMA_CHAT_MODEL,
        embed_model=embed_model or config.OLLAMA_EMBED_MODEL,
        anthropic_model=anthropic_model or config.ANTHROPIC_DEFAULT_MODEL,
    )
    project.ensure_dirs()
    projects[project.id] = project
    save_projects(projects)
    return project


def get_project(project_id: str) -> Project:
    projects = load_projects()
    project = projects.get(project_id)
    if project is None:
        raise ProjectNotFound(f"No such project: {project_id}")
    return project


def update_project(project_id: str, **changes) -> Project:
    projects = load_projects()
    project = projects.get(project_id)
    if project is None:
        raise ProjectNotFound(f"No such project: {project_id}")
    updated = Project(**{**project.to_dict(), **changes})
    projects[project_id] = updated
    save_projects(projects)
    return updated


def delete_project(project_id: str) -> None:
    projects = load_projects()
    project = projects.pop(project_id, None)
    if project is None:
        raise ProjectNotFound(f"No such project: {project_id}")
    if project.dir.exists():
        shutil.rmtree(project.dir)
    save_projects(projects)
