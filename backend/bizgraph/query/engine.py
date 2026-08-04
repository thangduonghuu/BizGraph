"""Shared query engine used identically by the CLI and the FastAPI routes:
`query`/`explain`/`path` all yield a stream of {"type": "token", ...}
events followed by one {"type": "done", ...} event carrying citations and
the subgraph actually used — so callers can highlight "why the AI
answered that way" without depending on the model's own formatting.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from bizgraph import config
from bizgraph.extraction.client_factory import get_client
from bizgraph.graph.models import Edge, Graph, Node
from bizgraph.graph.store import load_graph
from bizgraph.project import Project
from bizgraph.query.answer import build_answer_messages, build_citations
from bizgraph.query.retrieval import expand_subgraph, find_best_node_match, find_seed_nodes, shortest_path_nodes


async def _stream_grounded_answer(
    project: Project,
    *,
    question: str,
    nodes: list[Node],
    edges: list[Edge],
    model: str | None,
    history: list[dict[str, str]] | None,
) -> AsyncIterator[dict[str, Any]]:
    citations = build_citations(project, edges, nodes)
    messages = build_answer_messages(question=question, nodes=nodes, edges=edges, citations=citations, history=history)
    client = get_client(project)
    async for delta in client.chat_stream(model=model or project.active_model_for_chat(), messages=messages):
        yield {"type": "token", "content": delta}
    yield {
        "type": "done",
        "citations": citations,
        "subgraph": {"nodes": [n.id for n in nodes], "edges": [e.id for e in edges]},
    }


def _empty_graph_message(message: str) -> list[dict[str, Any]]:
    return [
        {"type": "token", "content": message},
        {"type": "done", "citations": [], "subgraph": {"nodes": [], "edges": []}},
    ]


async def _iter_static(events: list[dict[str, Any]]) -> AsyncIterator[dict[str, Any]]:
    for e in events:
        yield e


def _require_graph(project: Project) -> Graph | None:
    graph = load_graph(project)
    if graph is None or not graph.nodes:
        return None
    return graph


async def query(
    project: Project, question: str, *, history: list[dict[str, str]] | None = None, model: str | None = None
) -> AsyncIterator[dict[str, Any]]:
    graph = _require_graph(project)
    if graph is None:
        async for e in _iter_static(_empty_graph_message("The knowledge graph is empty — ingest documents and run `bizgraph build` first.")):
            yield e
        return

    seeds, retrieval_mode = await find_seed_nodes(project, graph, question)
    seed_ids = [nid for nid, score in seeds if score >= config.QUERY_SEED_MIN_SCORE]
    if not seed_ids and seeds:
        seed_ids = [seeds[0][0]]

    nodes, edges, truncated = expand_subgraph(graph, seed_ids)
    async for event in _stream_grounded_answer(
        project, question=question, nodes=nodes, edges=edges, model=model, history=history
    ):
        if event["type"] == "done":
            event["retrieval_mode"] = retrieval_mode
            event["truncated"] = truncated
            event["seed_node_ids"] = seed_ids
        yield event


async def explain(project: Project, entity_name: str, *, model: str | None = None) -> AsyncIterator[dict[str, Any]]:
    graph = _require_graph(project)
    if graph is None:
        async for e in _iter_static(_empty_graph_message("The knowledge graph is empty — ingest documents and run `bizgraph build` first.")):
            yield e
        return

    node = find_best_node_match(graph, entity_name)
    if node is None:
        async for e in _iter_static(_empty_graph_message(f"No entity matching '{entity_name}' was found in the graph.")):
            yield e
        return

    nodes, edges, truncated = expand_subgraph(graph, [node.id], hop_depth=2)
    question = (
        f"Explain everything known about {node.canonical_name} ({node.type}): its role, "
        "its relationships, and anything notable connected to it."
    )
    async for event in _stream_grounded_answer(
        project, question=question, nodes=nodes, edges=edges, model=model, history=None
    ):
        if event["type"] == "done":
            event["truncated"] = truncated
            event["entity_id"] = node.id
        yield event


async def path(
    project: Project, source_name: str, target_name: str, *, model: str | None = None
) -> AsyncIterator[dict[str, Any]]:
    graph = _require_graph(project)
    if graph is None:
        async for e in _iter_static(_empty_graph_message("The knowledge graph is empty — ingest documents and run `bizgraph build` first.")):
            yield e
        return

    source_node = find_best_node_match(graph, source_name)
    target_node = find_best_node_match(graph, target_name)
    if source_node is None or target_node is None:
        missing = source_name if source_node is None else target_name
        async for e in _iter_static(_empty_graph_message(f"No entity matching '{missing}' was found in the graph.")):
            yield e
        return

    path_ids = shortest_path_nodes(graph, source_node.id, target_node.id)
    if path_ids is None:
        async for e in _iter_static(
            [
                {
                    "type": "token",
                    "content": f"No connection found between {source_node.canonical_name} and {target_node.canonical_name} within the graph.",
                },
                {"type": "done", "citations": [], "subgraph": {"nodes": [], "edges": []}, "path": None},
            ]
        ):
            yield e
        return

    path_node_set = set(path_ids)
    nodes = [n for n in graph.nodes if n.id in path_node_set]
    edges = [e for e in graph.edges if e.source in path_node_set and e.target in path_node_set]
    question = (
        f"Describe how {source_node.canonical_name} connects to {target_node.canonical_name}, "
        "walking through this specific path step by step."
    )
    async for event in _stream_grounded_answer(
        project, question=question, nodes=nodes, edges=edges, model=model, history=None
    ):
        if event["type"] == "done":
            event["path"] = path_ids
        yield event
