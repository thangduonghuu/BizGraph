"""Read-only graph data endpoints — serve the same graph.json the CLI
reads, small enough (v1, single-user, local corpus) to send whole rather
than paginate."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from bizgraph.graph.store import load_graph

router = APIRouter()


@router.get("/graph")
async def get_graph() -> dict:
    graph = load_graph()
    if graph is None:
        return {
            "version": 1,
            "generated_at": None,
            "stats": {"node_count": 0, "edge_count": 0, "most_connected": [], "isolated_nodes": [], "bridges": []},
            "communities": [],
            "suggested_questions": [],
            "nodes": [],
            "edges": [],
        }
    return graph.model_dump()


@router.get("/graph/node/{node_id}")
async def get_node(node_id: str) -> dict:
    graph = load_graph()
    if graph is None:
        raise HTTPException(404, "Graph not built yet")
    node = next((n for n in graph.nodes if n.id == node_id), None)
    if node is None:
        raise HTTPException(404, "Node not found")
    edges = [e for e in graph.edges if e.source == node_id or e.target == node_id]
    return {"node": node.model_dump(), "edges": [e.model_dump() for e in edges]}


@router.get("/suggested-questions")
async def suggested_questions() -> list[dict]:
    graph = load_graph()
    if graph is None:
        return []
    return [q.model_dump() for q in graph.suggested_questions]
