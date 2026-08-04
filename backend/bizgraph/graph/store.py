"""Atomic load/save of a project's graph.json."""

from __future__ import annotations

import orjson

from bizgraph.graph.models import Graph
from bizgraph.project import Project


def load_graph(project: Project) -> Graph | None:
    if not project.graph_path.exists():
        return None
    return Graph.model_validate(orjson.loads(project.graph_path.read_bytes()))


def save_graph(project: Project, graph: Graph) -> None:
    project.ensure_dirs()
    tmp = project.graph_path.with_suffix(".json.tmp")
    tmp.write_bytes(orjson.dumps(graph.model_dump(), option=orjson.OPT_INDENT_2))
    tmp.replace(project.graph_path)
