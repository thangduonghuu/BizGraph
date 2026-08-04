"""Streaming query/explain/path endpoints, nested under
/api/projects/{project_id}/. Uses StreamingResponse (text/event-stream)
rather than a library that assumes EventSource, since /query needs to
send a POST body (the question) — something plain EventSource can't do."""

from __future__ import annotations

from collections.abc import AsyncIterator

import orjson
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from bizgraph.api.deps import get_project_or_404
from bizgraph.project import Project
from bizgraph.query import engine

router = APIRouter(prefix="/projects/{project_id}")


class QueryRequest(BaseModel):
    question: str
    history: list[dict[str, str]] | None = None
    model: str | None = None


def _sse(event: dict) -> str:
    return f"data: {orjson.dumps(event).decode()}\n\n"


async def _sse_stream(agen: AsyncIterator[dict]) -> AsyncIterator[str]:
    async for event in agen:
        yield _sse(event)


@router.post("/query")
async def query(req: QueryRequest, project: Project = Depends(get_project_or_404)) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.query(project, req.question, history=req.history, model=req.model)),
        media_type="text/event-stream",
    )


@router.get("/explain/{entity}")
async def explain(entity: str, model: str | None = None, project: Project = Depends(get_project_or_404)) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.explain(project, entity, model=model)),
        media_type="text/event-stream",
    )


@router.get("/path")
async def path(
    source: str, target: str, model: str | None = None, project: Project = Depends(get_project_or_404)
) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.path(project, source, target, model=model)),
        media_type="text/event-stream",
    )
