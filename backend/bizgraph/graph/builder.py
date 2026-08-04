"""Merges data/extractions/*.json into a single graph.json: runs entity
resolution, dedupes edges with provenance, runs community detection, and
computes graph stats + suggested starter questions.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone

import orjson
from slugify import slugify

from bizgraph.graph.community import detect_communities, label_communities
from bizgraph.graph.models import Edge, Graph, GraphStats, Mention, Node, Provenance, SuggestedQuestion
from bizgraph.graph.nxutil import edges_to_networkx
from bizgraph.graph.resolve import EntityMention, resolve_entities
from bizgraph.graph.store import save_graph
from bizgraph.project import Project
from bizgraph.taxonomy import Confidence


def _load_all_extractions(project: Project) -> list[dict]:
    if not project.extractions_dir.exists():
        return []
    out = []
    for path in sorted(project.extractions_dir.glob("*.json")):
        out.append(orjson.loads(path.read_bytes()))
    return out


def _node_id(entity_type: str, canonical_name: str, taken: set[str]) -> str:
    base = f"node_{entity_type.lower()}_{slugify(canonical_name)}"
    if base not in taken:
        return base
    i = 2
    while f"{base}-{i}" in taken:
        i += 1
    return f"{base}-{i}"


def build_graph(project: Project, *, use_llm_tiebreaker: bool = True, label_with_llm: bool = True) -> Graph:
    extractions = _load_all_extractions(project)

    entity_mentions: list[EntityMention] = []
    # relationship records kept alongside so we can resolve source/target
    # names to node ids using the same chunk-scoped lookup built below.
    rel_records: list[dict] = []

    for extraction in extractions:
        doc_id = extraction["doc_id"]
        for chunk_result in extraction["chunks"]:
            chunk_id = chunk_result["chunk_id"]
            for e in chunk_result["entities"]:
                entity_mentions.append(
                    EntityMention(
                        name=e["name"],
                        type=e["type"],
                        description=e.get("description", ""),
                        doc_id=doc_id,
                        chunk_id=chunk_id,
                    )
                )
            for r in chunk_result["relationships"]:
                rel_records.append({**r, "doc_id": doc_id, "chunk_id": chunk_id})

    resolved = resolve_entities(project, entity_mentions, use_llm_tiebreaker=use_llm_tiebreaker)

    # (chunk_id, lowercased raw name) -> index into `resolved`
    node_lookup: dict[tuple[str, str], int] = {}
    for idx, r in enumerate(resolved):
        for m in r.mentions:
            node_lookup.setdefault((m.chunk_id, m.name.lower().strip()), idx)

    taken_ids: set[str] = set()
    node_ids: list[str] = []
    for r in resolved:
        node_id = _node_id(r.type, r.canonical_name, taken_ids)
        taken_ids.add(node_id)
        node_ids.append(node_id)

    nodes: list[Node] = []
    for idx, r in enumerate(resolved):
        mentions = [Mention(doc_id=m.doc_id, chunk_id=m.chunk_id, raw_name=m.name) for m in r.mentions]
        nodes.append(
            Node(
                id=node_ids[idx],
                canonical_name=r.canonical_name,
                aliases=r.aliases,
                type=r.type,
                description=r.description,
                mentions=mentions,
            )
        )

    # Dedupe edges keyed by (source_node_id, relation, target_node_id),
    # merging provenance and computing weight + confidence-wins-if-any-EXTRACTED.
    edge_groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for r in rel_records:
        key = (r["chunk_id"], r["source"].lower().strip())
        tkey = (r["chunk_id"], r["target"].lower().strip())
        if key not in node_lookup or tkey not in node_lookup:
            continue  # defensive: schema.py already guarantees this in practice
        source_id = node_ids[node_lookup[key]]
        target_id = node_ids[node_lookup[tkey]]
        if source_id == target_id:
            continue  # self-loops from a same-cluster merge aren't meaningful edges
        edge_groups[(source_id, r["relation"], target_id)].append(
            {"doc_id": r["doc_id"], "chunk_id": r["chunk_id"], "confidence": r["confidence"]}
        )

    edges: list[Edge] = []
    for i, ((source_id, relation, target_id), records) in enumerate(edge_groups.items()):
        confidence = (
            Confidence.EXTRACTED.value
            if any(rec["confidence"] == Confidence.EXTRACTED.value for rec in records)
            else Confidence.INFERRED.value
        )
        provenance = [Provenance(doc_id=rec["doc_id"], chunk_id=rec["chunk_id"]) for rec in records]
        edges.append(
            Edge(
                id=f"edge_{i:05d}",
                source=source_id,
                target=target_id,
                relation=relation,
                confidence=confidence,
                weight=len(records),
                provenance=provenance,
            )
        )

    # networkx graph for community detection, degree, stats — undirected,
    # since "who is connected to whom" matters more here than edge direction.
    nx_graph = edges_to_networkx(node_ids, edges)

    partition = detect_communities(nx_graph)
    for node in nodes:
        node.community_id = partition.get(node.id)
        node.degree = nx_graph.degree(node.id) if node.id in nx_graph else 0

    communities_nodes: dict[int, list[Node]] = defaultdict(list)
    for node in nodes:
        if node.community_id is not None:
            communities_nodes[node.community_id].append(node)

    node_by_id = {n.id: n for n in nodes}
    edges_by_community: dict[int, list[str]] = defaultdict(list)
    for e in edges:
        cid_s = node_by_id[e.source].community_id
        cid_t = node_by_id[e.target].community_id
        if cid_s == cid_t and cid_s is not None:
            edges_by_community[cid_s].append(
                f"{node_by_id[e.source].canonical_name} -> {e.relation} -> {node_by_id[e.target].canonical_name}"
            )

    if label_with_llm and communities_nodes:
        communities = label_communities(project, dict(communities_nodes), dict(edges_by_community))
    else:
        communities = _fallback_communities(communities_nodes)

    # --- stats ---
    degrees = {n.id: n.degree for n in nodes}
    most_connected = [
        {"node_id": nid, "degree": deg}
        for nid, deg in sorted(degrees.items(), key=lambda kv: kv[1], reverse=True)[:10]
        if deg > 0
    ]
    isolated_nodes = [nid for nid, deg in degrees.items() if deg == 0]

    bridge_scores: Counter[str] = Counter()
    for node in nodes:
        if node.community_id is None:
            continue
        neighbor_communities = {
            node_by_id[nbr].community_id
            for nbr in nx_graph.neighbors(node.id)
            if node_by_id[nbr].community_id != node.community_id
        }
        if len(neighbor_communities) >= 2:
            bridge_scores[node.id] = len(neighbor_communities)
    bridges = [nid for nid, _ in bridge_scores.most_common(10)]

    stats = GraphStats(
        node_count=len(nodes),
        edge_count=len(edges),
        most_connected=most_connected,
        isolated_nodes=isolated_nodes,
        bridges=bridges,
    )

    suggested_questions = _generate_suggested_questions(nodes, edges, node_by_id)

    graph = Graph(
        generated_at=datetime.now(timezone.utc).isoformat(),
        stats=stats,
        communities=communities,
        suggested_questions=suggested_questions,
        nodes=nodes,
        edges=edges,
    )
    save_graph(project, graph)
    return graph


def _fallback_communities(communities_nodes: dict[int, list[Node]]):
    from bizgraph.graph.models import Community

    out = []
    for cid, cnodes in communities_nodes.items():
        top = max(cnodes, key=lambda n: n.degree, default=None)
        extra = len(cnodes) - 1
        label = f"Cluster {cid}: {top.canonical_name}" + (f" + {extra} others" if extra > 0 else "") if top else f"Cluster {cid}"
        out.append(Community(id=cid, label=label, node_ids=[n.id for n in cnodes]))
    return out


def _generate_suggested_questions(nodes: list[Node], edges: list[Edge], node_by_id: dict[str, Node]) -> list[SuggestedQuestion]:
    """Deterministic (non-LLM) heuristic: surface a handful of natural
    questions from the most-connected nodes and the relation types they
    participate in — cheap, always available even if every LLM call in
    the pipeline failed."""
    top_nodes = sorted(nodes, key=lambda n: n.degree, reverse=True)[:6]
    out: list[SuggestedQuestion] = []
    outgoing = defaultdict(set)
    incoming = defaultdict(set)
    for e in edges:
        outgoing[e.source].add(e.relation)
        incoming[e.target].add(e.relation)

    for node in top_nodes:
        name = node.canonical_name
        if "owns" in outgoing[node.id]:
            out.append(SuggestedQuestion(question=f"What does {name} own?", entity_ids=[node.id]))
        elif "owns" in incoming[node.id]:
            out.append(SuggestedQuestion(question=f"Who owns {name}?", entity_ids=[node.id]))
        elif "reports_to" in incoming[node.id]:
            out.append(SuggestedQuestion(question=f"Who reports to {name}?", entity_ids=[node.id]))
        elif "depends_on" in outgoing[node.id]:
            out.append(SuggestedQuestion(question=f"What does {name} depend on?", entity_ids=[node.id]))
        else:
            out.append(SuggestedQuestion(question=f"Tell me about {name}.", entity_ids=[node.id]))
    return out[:8]
