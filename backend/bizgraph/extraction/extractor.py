"""Per-chunk extraction orchestration: reads <project>/chunks/<doc_id>.json,
calls the project's configured LLM provider for each chunk (bounded
concurrency), validates/repairs the JSON output against the taxonomy, and
writes <project>/extractions/<doc_id>.json.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

import anthropic
import httpx
import orjson

from bizgraph import config
from bizgraph.extraction.anthropic_client import AnthropicNotConfigured
from bizgraph.extraction.client_factory import LLMClient, get_client
from bizgraph.extraction.ollama_client import OllamaError
from bizgraph.extraction.prompts import build_messages, build_repair_messages
from bizgraph.extraction.schema import CleanExtraction, SchemaError, clean_and_validate, parse_raw
from bizgraph.ingestion import manifest as manifest_mod
from bizgraph.project import Project

_RETRYABLE_ERRORS = (SchemaError, OllamaError, httpx.HTTPError, AnthropicNotConfigured, anthropic.APIError)


async def extract_chunk(
    client: LLMClient, *, model: str, section_title: str | None, text: str
) -> tuple[CleanExtraction, int, bool]:
    """Returns (result, retries_used, failed). On repeated failure, returns
    an empty CleanExtraction with failed=True rather than raising, so one
    bad chunk never aborts the whole document."""
    messages = build_messages(section_title=section_title, text=text)
    last_content = ""
    last_error = ""
    for attempt in range(config.OLLAMA_MAX_RETRIES + 1):
        try:
            temperature = 0.1 if attempt == 0 else 0.0
            content = await client.chat_json(model=model, messages=messages, temperature=temperature)
            last_content = content
            raw = parse_raw(content)
            clean = clean_and_validate(raw)
            return clean, attempt, False
        except _RETRYABLE_ERRORS as exc:
            last_error = str(exc)
            if isinstance(exc, AnthropicNotConfigured):
                break  # no API key — retrying won't help, fail fast
            messages = build_repair_messages(
                original_messages=messages, bad_output=last_content, error=last_error
            )
    return CleanExtraction(entities=[], relationships=[], warnings=[f"failed: {last_error}"]), config.OLLAMA_MAX_RETRIES, True


async def extract_document_async(project: Project, doc_id: str, *, model: str | None = None) -> dict[str, Any]:
    model = model or project.active_model_for_extract()
    chunk_path = project.chunks_dir / f"{doc_id}.json"
    chunks = orjson.loads(chunk_path.read_bytes())

    client = get_client(project)
    semaphore = asyncio.Semaphore(config.OLLAMA_CONCURRENCY)
    results: list[dict[str, Any] | None] = [None] * len(chunks)

    async def worker(i: int, chunk: dict[str, Any]) -> None:
        async with semaphore:
            clean, retries, failed = await extract_chunk(
                client,
                model=model,
                section_title=chunk.get("section_title"),
                text=chunk["text"],
            )
            results[i] = {
                "chunk_id": chunk["chunk_id"],
                "entities": [e.model_dump() for e in clean.entities],
                "relationships": [r.model_dump() for r in clean.relationships],
                "warnings": clean.warnings,
                "retries": retries,
                "failed": failed,
            }

    await asyncio.gather(*(worker(i, c) for i, c in enumerate(chunks)))

    failed_chunk_ids = [r["chunk_id"] for r in results if r and r["failed"]]
    payload = {
        "doc_id": doc_id,
        "model": model,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "chunks": results,
        "failed_chunk_ids": failed_chunk_ids,
    }
    project.extractions_dir.mkdir(parents=True, exist_ok=True)
    out_path = project.extractions_dir / f"{doc_id}.json"
    out_path.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))

    manifest_mod.mark_processed(
        project,
        doc_id,
        success=len(failed_chunk_ids) < len(chunks) or len(chunks) == 0,
        error=(f"{len(failed_chunk_ids)}/{len(chunks)} chunks failed extraction" if failed_chunk_ids else None),
    )
    return payload


async def extract_all_async(
    project: Project, doc_ids: list[str] | None = None, *, model: str | None = None
) -> list[dict[str, Any]]:
    documents = manifest_mod.load_manifest(project)
    ids = doc_ids if doc_ids is not None else list(documents.keys())
    results = []
    for doc_id in ids:
        results.append(await extract_document_async(project, doc_id, model=model))
    return results


def extract_document(project: Project, doc_id: str, *, model: str | None = None) -> dict[str, Any]:
    return asyncio.run(extract_document_async(project, doc_id, model=model))


def extract_all(project: Project, doc_ids: list[str] | None = None, *, model: str | None = None) -> list[dict[str, Any]]:
    return asyncio.run(extract_all_async(project, doc_ids, model=model))
