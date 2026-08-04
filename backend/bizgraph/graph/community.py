"""Community detection (Louvain, via python-louvain — python-igraph is a
painful build on Apple Silicon and Louvain is the well-established
substitute the spec itself invites: "Leiden or similar"), plus one small
LLM call per community to generate a human-readable label/summary.
"""

from __future__ import annotations

import asyncio
import json

import networkx as nx
from community import community_louvain

from bizgraph.extraction.client_factory import LLMClient, get_client
from bizgraph.graph.models import Community, Node
from bizgraph.project import Project


def detect_communities(graph: nx.Graph) -> dict[str, int]:
    """Returns node_id -> community_id. Isolated nodes each get their own
    singleton community id (continuing the numbering) rather than being
    lumped together, since they have nothing in common besides isolation."""
    if graph.number_of_nodes() == 0:
        return {}
    connected_nodes = {n for n in graph.nodes if graph.degree(n) > 0}
    isolated_nodes = set(graph.nodes) - connected_nodes

    partition: dict[str, int] = {}
    if connected_nodes:
        subgraph = graph.subgraph(connected_nodes)
        partition = community_louvain.best_partition(subgraph, random_state=42)

    next_id = (max(partition.values()) + 1) if partition else 0
    for node in isolated_nodes:
        partition[node] = next_id
        next_id += 1
    return partition


async def _label_community(client: LLMClient, model: str, nodes: list[Node], edges_desc: list[str]) -> tuple[str, str]:
    top_nodes = sorted(nodes, key=lambda n: n.degree, reverse=True)[:8]
    payload = {
        "entities": [
            {"name": n.canonical_name, "type": n.type, "description": n.description} for n in top_nodes
        ],
        "relationships": edges_desc[:15],
    }
    system = (
        "You label a cluster of related business entities. Given the entities and "
        "relationships in this cluster, respond with ONLY JSON: "
        '{"label": "short 2-4 word label", "summary": "one sentence summary"}'
    )
    try:
        content = await client.chat_json(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload)},
            ],
            temperature=0.2,
        )
        obj = json.loads(content)
        return str(obj.get("label", "")).strip(), str(obj.get("summary", "")).strip()
    except Exception:  # noqa: BLE001
        return "", ""


def label_communities(
    project: Project, communities: dict[int, list[Node]], edges_by_community: dict[int, list[str]]
) -> list[Community]:
    client = get_client(project)
    model = project.active_model_for_extract()

    async def label_all() -> list[tuple[int, str, str]]:
        results = []
        for cid, nodes in communities.items():
            label, summary = await _label_community(client, model, nodes, edges_by_community.get(cid, []))
            results.append((cid, label, summary))
        return results

    labeled = asyncio.run(label_all())

    out: list[Community] = []
    for cid, label, summary in labeled:
        nodes = communities[cid]
        if not label:
            top = max(nodes, key=lambda n: n.degree, default=None)
            extra = len(nodes) - 1
            label = f"Cluster {cid}: {top.canonical_name}" + (f" + {extra} others" if extra > 0 else "") if top else f"Cluster {cid}"
        out.append(Community(id=cid, label=label, node_ids=[n.id for n in nodes], summary=summary))
    return out
