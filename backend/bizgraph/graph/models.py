"""Pydantic models for the merged graph.json — the single persisted store
the query engine, CLI, and API all read."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class Mention(BaseModel):
    doc_id: str
    chunk_id: str
    raw_name: str


class Node(BaseModel):
    id: str
    canonical_name: str
    aliases: list[str] = []
    type: str
    description: str = ""
    community_id: int | None = None
    degree: int = 0
    mentions: list[Mention] = []


class Provenance(BaseModel):
    doc_id: str
    chunk_id: str


class Edge(BaseModel):
    id: str
    source: str  # node id
    target: str  # node id
    relation: str
    confidence: str
    weight: int = 1
    provenance: list[Provenance] = []


class Community(BaseModel):
    id: int
    label: str
    node_ids: list[str]
    summary: str = ""


class SuggestedQuestion(BaseModel):
    question: str
    entity_ids: list[str] = []


class GraphStats(BaseModel):
    node_count: int = 0
    edge_count: int = 0
    most_connected: list[dict[str, Any]] = []
    isolated_nodes: list[str] = []
    bridges: list[str] = []


class Graph(BaseModel):
    version: int = 1
    generated_at: str
    stats: GraphStats = GraphStats()
    communities: list[Community] = []
    suggested_questions: list[SuggestedQuestion] = []
    nodes: list[Node] = []
    edges: list[Edge] = []
