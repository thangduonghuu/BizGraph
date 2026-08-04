"""Finds likely-relevant seed entities for a question, then expands an
N-hop subgraph around them. Retrieval defaults to keyword/fuzzy matching
(rapidfuzz) and only upgrades to embedding-based matching if
OLLAMA_EMBED_MODEL is *already* pulled — never auto-pulled, consistent
with never surprising the user with a multi-GB download.
"""

from __future__ import annotations

import math

import orjson
from rapidfuzz import fuzz, process

from bizgraph import config
from bizgraph.extraction.ollama_client import OllamaClient
from bizgraph.graph.models import Edge, Graph, Node
from bizgraph.graph.nxutil import to_networkx

import networkx as nx


def _fuzzy_seed_nodes(graph: Graph, question: str, top_k: int) -> list[tuple[str, float]]:
    choices = {n.id: f"{n.canonical_name} {' '.join(n.aliases)} {n.type}" for n in graph.nodes}
    if not choices:
        return []
    matches = process.extract(question, choices, scorer=fuzz.token_set_ratio, limit=top_k)
    # rapidfuzz process.extract on a dict yields (choice_value, score, key)
    return [(key, score) for _choice, score, key in matches if score > 0]


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _load_embedding_cache() -> dict[str, dict]:
    if not config.EMBEDDINGS_PATH.exists():
        return {}
    return orjson.loads(config.EMBEDDINGS_PATH.read_bytes())


def _save_embedding_cache(cache: dict[str, dict]) -> None:
    config.ensure_data_dirs()
    config.EMBEDDINGS_PATH.write_bytes(orjson.dumps(cache))


async def _embedding_seed_nodes(
    client: OllamaClient, graph: Graph, question: str, top_k: int
) -> list[tuple[str, float]]:
    cache = _load_embedding_cache()
    changed = False
    for node in graph.nodes:
        text = f"{node.canonical_name}: {node.description}"
        cached = cache.get(node.id)
        if cached is None or cached.get("text") != text:
            embedding = await client.embed(model=config.OLLAMA_EMBED_MODEL, text=text)
            cache[node.id] = {"text": text, "embedding": embedding}
            changed = True
    if changed:
        _save_embedding_cache(cache)

    q_embedding = await client.embed(model=config.OLLAMA_EMBED_MODEL, text=question)
    scored = [
        (node_id, _cosine(q_embedding, entry["embedding"]) * 100)
        for node_id, entry in cache.items()
        if node_id in {n.id for n in graph.nodes}
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]


async def find_seed_nodes(
    graph: Graph, question: str, top_k: int = config.QUERY_TOP_K_SEEDS
) -> tuple[list[tuple[str, float]], str]:
    """Returns (scored seed node ids, retrieval_mode)."""
    client = OllamaClient()
    if await client.has_model(config.OLLAMA_EMBED_MODEL):
        try:
            return await _embedding_seed_nodes(client, graph, question, top_k), "embedding"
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
