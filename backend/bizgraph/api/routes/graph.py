"""Read-only graph data endpoints, nested under /api/projects/{project_id}/
— serve the same graph.json the CLI reads, small enough (v1, single-user,
local-scale corpus per project) to send whole rather than paginate."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from bizgraph.api.deps import get_project_or_404
from bizgraph.graph.store import load_graph
from bizgraph.project import Project

router = APIRouter(prefix="/projects/{project_id}")


@router.get("/graph")
async def get_graph(project: Project = Depends(get_project_or_404)) -> dict:
    graph = load_graph(project)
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
async def get_node(node_id: str, project: Project = Depends(get_project_or_404)) -> dict:
    graph = load_graph(project)
    if graph is None:
        raise HTTPException(404, "Graph not built yet")
    node = next((n for n in graph.nodes if n.id == node_id), None)
    if node is None:
        raise HTTPException(404, "Node not found")
    edges = [e for e in graph.edges if e.source == node_id or e.target == node_id]
    return {"node": node.model_dump(), "edges": [e.model_dump() for e in edges]}


@router.get("/suggested-questions")
async def suggested_questions(project: Project = Depends(get_project_or_404)) -> list[dict]:
    graph = load_graph(project)
    if graph is None:
        return []
    return [q.model_dump() for q in graph.suggested_questions]
