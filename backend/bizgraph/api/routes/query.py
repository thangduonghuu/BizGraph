"""Streaming query/explain/path endpoints. Uses StreamingResponse
(text/event-stream) rather than a library that assumes EventSource,
since /query needs to send a POST body (the question) — something plain
EventSource can't do."""

from __future__ import annotations

from collections.abc import AsyncIterator

import orjson
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from bizgraph.query import engine

router = APIRouter()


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
async def query(req: QueryRequest) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.query(req.question, history=req.history, model=req.model)),
        media_type="text/event-stream",
    )


@router.get("/explain/{entity}")
async def explain(entity: str, model: str | None = None) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.explain(entity, model=model)),
        media_type="text/event-stream",
    )


@router.get("/path")
async def path(source: str, target: str, model: str | None = None) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(engine.path(source, target, model=model)),
        media_type="text/event-stream",
    )
