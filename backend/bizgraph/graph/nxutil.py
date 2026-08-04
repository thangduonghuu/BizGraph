"""Shared networkx conversion — used by both the community-detection pass
in builder.py and the query engine's subgraph expansion, so there's one
definition of "how our Edge list becomes a networkx graph"."""

from __future__ import annotations

from collections.abc import Iterable

import networkx as nx

from bizgraph.graph.models import Edge, Graph


def edges_to_networkx(node_ids: Iterable[str], edges: Iterable[Edge]) -> nx.Graph:
    g = nx.Graph()
    g.add_nodes_from(node_ids)
    for e in edges:
        if g.has_edge(e.source, e.target):
            g[e.source][e.target]["weight"] += e.weight
        else:
            g.add_edge(e.source, e.target, weight=e.weight)
    return g


def to_networkx(graph: Graph) -> nx.Graph:
    return edges_to_networkx((n.id for n in graph.nodes), graph.edges)
