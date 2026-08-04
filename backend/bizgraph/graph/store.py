"""Atomic load/save of graph.json."""

from __future__ import annotations

import orjson

from bizgraph import config
from bizgraph.graph.models import Graph


def load_graph() -> Graph | None:
    if not config.GRAPH_PATH.exists():
        return None
    return Graph.model_validate(orjson.loads(config.GRAPH_PATH.read_bytes()))


def save_graph(graph: Graph) -> None:
    config.ensure_data_dirs()
    tmp = config.GRAPH_PATH.with_suffix(".json.tmp")
    tmp.write_bytes(orjson.dumps(graph.model_dump(), option=orjson.OPT_INDENT_2))
    tmp.replace(config.GRAPH_PATH)
