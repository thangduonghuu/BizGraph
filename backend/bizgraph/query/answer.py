"""Builds the final answer prompt (scoped subgraph + numbered source
excerpts + question) for whichever provider the project uses. Citations
are computed independently of the model's inline markers, from the
subgraph's own provenance — so click targets never depend on the model
formatting things correctly.
"""

from __future__ import annotations

from typing import Any

import orjson

from bizgraph.graph.models import Edge, Node
from bizgraph.ingestion import manifest as manifest_mod
from bizgraph.project import Project

SYSTEM_PROMPT = """You are a business knowledge assistant. Answer the user's question using \
ONLY the entities, relationships, and source excerpts provided below — this is everything \
retrieved from the company's knowledge graph for this question. If the provided \
information doesn't answer the question, say so plainly rather than guessing.

Relationships are tagged EXTRACTED (explicitly stated in a source document) or INFERRED \
(derived indirectly) — mention this distinction when it's relevant to your confidence.

Cite claims using bracketed numbers like [1], [2] that refer to the numbered source \
excerpts given to you. Keep the answer concise and direct."""


def _load_chunk_text(project: Project, doc_id: str, chunk_id: str) -> tuple[str, dict]:
    chunk_path = project.chunks_dir / f"{doc_id}.json"
    if not chunk_path.exists():
        return "", {}
    chunks = orjson.loads(chunk_path.read_bytes())
    for c in chunks:
        if c["chunk_id"] == chunk_id:
            return c["text"], c["location"]
    return "", {}


def build_citations(project: Project, edges: list[Edge], nodes: list[Node]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    ordered: list[tuple[str, str]] = []
    for e in edges:
        for p in e.provenance:
            key = (p.doc_id, p.chunk_id)
            if key not in seen:
                seen.add(key)
                ordered.append(key)
    for n in nodes:
        for m in n.mentions:
            key = (m.doc_id, m.chunk_id)
            if key not in seen:
                seen.add(key)
                ordered.append(key)

    documents = manifest_mod.load_manifest(project)
    citations = []
    for i, (doc_id, chunk_id) in enumerate(ordered, start=1):
        text, location = _load_chunk_text(project, doc_id, chunk_id)
        rec = documents.get(doc_id)
        citations.append(
            {
                "index": i,
                "doc_id": doc_id,
                "chunk_id": chunk_id,
                "filename": rec.filename if rec else doc_id,
                "location": location,
                "snippet": text[:400],
            }
        )
    return citations


def _format_subgraph(nodes: list[Node], edges: list[Edge]) -> str:
    node_lines = [f"- {n.id}: {n.canonical_name} ({n.type}) — {n.description}" for n in nodes]
    edge_lines = [
        f"- {e.source} -{e.relation}-> {e.target} [{e.confidence}]" for e in edges
    ]
    return "Entities:\n" + "\n".join(node_lines) + "\n\nRelationships:\n" + "\n".join(edge_lines)


def _format_excerpts(citations: list[dict[str, Any]]) -> str:
    lines = []
    for c in citations:
        loc = c["location"]
        loc_str = ", ".join(f"{k}={v}" for k, v in loc.items()) if loc else "n/a"
        lines.append(f"[{c['index']}] {c['filename']} ({loc_str}): {c['snippet']}")
    return "\n".join(lines)


def build_answer_messages(
    *, question: str, nodes: list[Node], edges: list[Edge], citations: list[dict[str, Any]], history: list[dict[str, str]] | None = None
) -> list[dict[str, str]]:
    context = (
        f"{_format_subgraph(nodes, edges)}\n\nSource excerpts:\n{_format_excerpts(citations)}"
    )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": f"{context}\n\nQuestion: {question}"})
    return messages
