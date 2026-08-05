"""Finds likely-relevant seed entities for a question, then expands an
N-hop subgraph around them. Retrieval defaults to keyword/fuzzy matching
(rapidfuzz) and only upgrades to embedding-based matching (via Qdrant) for
Ollama projects whose configured embed model is *already* pulled — never
auto-pulled, consistent with never surprising the user with a multi-GB
download. Anthropic has no embeddings endpoint, so Anthropic-provider
projects always use keyword/fuzzy retrieval.
"""

from __future__ import annotations

import networkx as nx
from rapidfuzz import fuzz, process

from bizgraph import config
from bizgraph.extraction.client_factory import get_client
from bizgraph.extraction.ollama_client import OllamaClient
from bizgraph.graph import vectorstore
from bizgraph.graph.models import Edge, Graph, Node
from bizgraph.graph.nxutil import to_networkx
from bizgraph.project import Project


def _fuzzy_seed_nodes(graph: Graph, question: str, top_k: int) -> list[tuple[str, float]]:
    choices = {n.id: f"{n.canonical_name} {' '.join(n.aliases)} {n.type}" for n in graph.nodes}
    if not choices:
        return []
    matches = process.extract(question, choices, scorer=fuzz.token_set_ratio, limit=top_k)
    # rapidfuzz process.extract on a dict yields (choice_value, score, key)
    return [(key, score) for _choice, score, key in matches if score > 0]


async def _embedding_seed_nodes(
    client: OllamaClient, project: Project, graph: Graph, question: str, top_k: int
) -> list[tuple[str, float]]:
    """Embeds any graph nodes not already in Qdrant (or whose text changed),
    upserts them, then does a real vector similarity search for the seeds."""
    existing = vectorstore.existing_texts(project)
    to_embed: dict[str, tuple[str, list[float]]] = {}
    for node in graph.nodes:
        text = f"{node.canonical_name}: {node.description}"
        if existing.get(node.id) != text:
            embedding = await client.embed(model=project.embed_model, text=text)
            to_embed[node.id] = (text, embedding)
    if to_embed:
        vectorstore.upsert_nodes(project, to_embed)

    q_embedding = await client.embed(model=project.embed_model, text=question)
    return vectorstore.search(project, q_embedding, top_k)


async def find_seed_nodes(
    project: Project, graph: Graph, question: str, top_k: int = config.QUERY_TOP_K_SEEDS
) -> tuple[list[tuple[str, float]], str]:
    """Returns (scored seed node ids, retrieval_mode)."""
    if project.provider == "ollama":
        client = get_client(project)
        if await client.has_model(project.embed_model):
            try:
                return await _embedding_seed_nodes(client, project, graph, question, top_k), "embedding"
            except Exception:  # noqa: BLE001 — fall back rather than fail the query
                pass
    return _fuzzy_seed_nodes(graph, question, top_k), "keyword"


def expand_subgraph(
    graph: Graph,
    seed_ids: list[str],
    *,
    hop_depth: int = config.QUERY_HOP_DEPTH,
    max_nodes: int = config.QUERY_MAX_SUBGRAPH_NODES,
) -> tuple[list[Node], list[Edge], bool]:
    nx_graph = to_networkx(graph)
    node_by_id = {n.id: n for n in graph.nodes}

    node_ids: set[str] = set(seed_ids)
    for seed in seed_ids:
        if seed not in nx_graph:
            continue
        node_ids.update(nx.ego_graph(nx_graph, seed, radius=hop_depth).nodes)

    truncated = False
    if len(node_ids) > max_nodes:
        truncated = True
        ranked = sorted(
            node_ids,
            key=lambda nid: (nid not in seed_ids, -node_by_id[nid].degree if nid in node_by_id else 0),
        )
        node_ids = set(ranked[:max_nodes])

    nodes = [n for n in graph.nodes if n.id in node_ids]
    edges = [e for e in graph.edges if e.source in node_ids and e.target in node_ids]
    return nodes, edges, truncated


def shortest_path_nodes(graph: Graph, source_id: str, target_id: str, *, max_length: int = 4) -> list[str] | None:
    nx_graph = to_networkx(graph)
    if source_id not in nx_graph or target_id not in nx_graph:
        return None
    try:
        path = nx.shortest_path(nx_graph, source_id, target_id)
    except nx.NetworkXNoPath:
        return None
    if len(path) - 1 > max_length:
        return None
    return path


def find_best_node_match(graph: Graph, name: str) -> Node | None:
    """Simple single-entity lookup for `explain`/`path` — exact/alias match
    first, then best fuzzy match."""
    name_lower = name.strip().lower()
    for node in graph.nodes:
        if node.canonical_name.lower() == name_lower or name_lower in (a.lower() for a in node.aliases):
            return node
    choices = {n.id: n.canonical_name for n in graph.nodes}
    if not choices:
        return None
    match = process.extractOne(name, choices, scorer=fuzz.token_set_ratio)
    if match is None or match[1] < config.ENTITY_FUZZY_AMBIGUOUS_THRESHOLD:
        return None
    node_id = match[2]
    return next(n for n in graph.nodes if n.id == node_id)
