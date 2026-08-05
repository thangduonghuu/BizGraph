"""Qdrant-backed vector store for embedding-based entity retrieval.

One collection per project (`bizgraph_<project_id>`), one point per graph
node. Node ids in this codebase are slugs (e.g. `node_person_jane-doe`),
but Qdrant point ids must be an unsigned int or a UUID -- so points are
keyed by a UUID5 derived deterministically from (project_id, node_id), with
the original node id kept in the payload to map results back to the graph.
"""

from __future__ import annotations

import uuid

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from bizgraph import config
from bizgraph.project import Project

_client: QdrantClient | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=config.QDRANT_URL)
    return _client


def _collection_name(project: Project) -> str:
    return f"bizgraph_{project.id}"


def _point_id(project: Project, node_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{project.id}:{node_id}"))


def _ensure_collection(client: QdrantClient, name: str, vector_size: int) -> None:
    if client.collection_exists(name):
        return
    client.create_collection(
        collection_name=name,
        vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
    )


def existing_texts(project: Project) -> dict[str, str]:
    """node_id -> already-embedded text, for every point stored for this project.

    Used to skip re-embedding nodes whose text hasn't changed since the last
    call, same purpose the old local JSON cache served.
    """
    client = get_client()
    name = _collection_name(project)
    if not client.collection_exists(name):
        return {}
    texts: dict[str, str] = {}
    next_offset = None
    while True:
        points, next_offset = client.scroll(
            collection_name=name, limit=256, offset=next_offset, with_payload=True
        )
        for point in points:
            texts[point.payload["node_id"]] = point.payload["text"]
        if next_offset is None:
            break
    return texts


def upsert_nodes(project: Project, entries: dict[str, tuple[str, list[float]]]) -> None:
    """entries: node_id -> (embedded_text, embedding_vector)."""
    if not entries:
        return
    client = get_client()
    name = _collection_name(project)
    vector_size = len(next(iter(entries.values()))[1])
    _ensure_collection(client, name, vector_size)
    points = [
        qmodels.PointStruct(
            id=_point_id(project, node_id),
            vector=vector,
            payload={"node_id": node_id, "text": text},
        )
        for node_id, (text, vector) in entries.items()
    ]
    client.upsert(collection_name=name, points=points)


def search(project: Project, query_vector: list[float], top_k: int) -> list[tuple[str, float]]:
    """Returns [(node_id, score_0_to_100), ...], best first."""
    client = get_client()
    name = _collection_name(project)
    if not client.collection_exists(name):
        return []
    result = client.query_points(collection_name=name, query=query_vector, limit=top_k)
    return [(point.payload["node_id"], point.score * 100) for point in result.points]


def delete_project_collection(project: Project) -> None:
    client = get_client()
    name = _collection_name(project)
    if client.collection_exists(name):
        client.delete_collection(name)
