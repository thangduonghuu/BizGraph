"""Entity resolution: merges entity mentions across chunks/documents into
canonical nodes.

Two merge passes:
1. Exact match on normalized name (case/punctuation/org-suffix stripped) —
   merges regardless of type. This matters in practice: an 8B extraction
   model sometimes types the same literal entity inconsistently across
   chunks (e.g. "Core API" as Product in one chunk, System in another),
   and requiring identical types for an *exact* name match would needlessly
   split it into two nodes.
2. Fuzzy match (rapidfuzz) on remaining entities, scoped to the cluster's
   majority type — this is where the type hard-filter the spec calls for
   applies, since a near-but-not-exact name match (e.g. "Widget Corp" vs
   "Widget Team") is exactly the case where type is the signal that
   prevents a false merge.
Ambiguous fuzzy scores get queued for a batched LLM tiebreaker call,
cached in resolution_cache.json so rebuilds don't re-ask.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections import Counter
from dataclasses import dataclass, field

import orjson
from rapidfuzz import fuzz

from bizgraph import config
from bizgraph.extraction.client_factory import LLMClient, get_client
from bizgraph.project import Project

_ORG_SUFFIXES = re.compile(
    r"\b(inc|incorporated|corp|corporation|llc|co|company|ltd|limited)\.?\b", re.IGNORECASE
)
_PUNCT = re.compile(r"[^\w\s]")


def normalize_name(name: str) -> str:
    n = name.strip().lower()
    # Treat apostrophes as word boundaries (not deletions) so a possessive
    # like "Jane Doe's" doesn't collapse into "does" once the punctuation
    # stripping below removes the apostrophe.
    n = n.replace("'", " ")
    n = _ORG_SUFFIXES.sub("", n)
    n = _PUNCT.sub("", n)
    n = re.sub(r"\s+", " ", n).strip()
    return n


@dataclass
class EntityMention:
    name: str
    type: str
    description: str
    doc_id: str
    chunk_id: str


@dataclass
class ResolvedEntity:
    canonical_name: str
    type: str
    description: str
    aliases: list[str]
    mentions: list[EntityMention]


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _load_cache(project: Project) -> dict[str, bool]:
    if not project.resolution_cache_path.exists():
        return {}
    return orjson.loads(project.resolution_cache_path.read_bytes())


def _save_cache(project: Project, cache: dict[str, bool]) -> None:
    project.ensure_dirs()
    project.resolution_cache_path.write_bytes(orjson.dumps(cache, option=orjson.OPT_INDENT_2))


def _cache_key(name_a: str, name_b: str, type_a: str, type_b: str) -> str:
    pair = sorted([(name_a, type_a), (name_b, type_b)])
    return f"{pair[0][0]}|{pair[0][1]}::{pair[1][0]}|{pair[1][1]}"


async def _llm_tiebreak_batch(
    client: LLMClient, model: str, pairs: list[tuple[EntityMention, EntityMention]]
) -> list[bool]:
    if not pairs:
        return []
    items = []
    for i, (a, b) in enumerate(pairs):
        items.append(
            {
                "index": i,
                "a": {"name": a.name, "type": a.type, "description": a.description},
                "b": {"name": b.name, "type": b.type, "description": b.description},
            }
        )
    system = (
        "You are resolving whether two extracted business-entity mentions refer to the "
        "SAME real-world thing. Respond with ONLY JSON: "
        '{"results": [{"index": 0, "same_entity": true}, ...]} covering every input index.'
    )
    user = json.dumps({"pairs": items})
    try:
        content = await client.chat_json(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.0,
        )
        obj = json.loads(content)
        by_index = {r["index"]: bool(r["same_entity"]) for r in obj.get("results", [])}
        return [by_index.get(i, False) for i in range(len(pairs))]
    except Exception:  # noqa: BLE001 — safer to under-merge than crash the build
        return [False] * len(pairs)


def resolve_entities(
    project: Project, mentions: list[EntityMention], *, use_llm_tiebreaker: bool = True
) -> list[ResolvedEntity]:
    """Synchronous entry point (used by the graph builder). Runs the async
    LLM tiebreaker batch internally via asyncio.run."""
    n = len(mentions)
    uf = _UnionFind(n)
    normalized = [normalize_name(m.name) for m in mentions]

    # Pass 1: exact normalized-name match, regardless of type.
    by_norm: dict[str, list[int]] = {}
    for i, key in enumerate(normalized):
        by_norm.setdefault(key, []).append(i)
    for indices in by_norm.values():
        for idx in indices[1:]:
            uf.union(indices[0], idx)

    # Build one representative index per exact-name group for fuzzy matching
    # (comparing every mention pairwise would be redundant and slow).
    group_reps: list[int] = [indices[0] for indices in by_norm.values()]

    cache = _load_cache(project)
    ambiguous_pairs: list[tuple[int, int]] = []

    for gi in range(len(group_reps)):
        for gj in range(gi + 1, len(group_reps)):
            ri, rj = group_reps[gi], group_reps[gj]
            if uf.find(ri) == uf.find(rj):
                continue
            key_i, key_j = normalized[ri], normalized[rj]
            if not key_i or not key_j:
                continue
            type_i = mentions[ri].type
            type_j = mentions[rj].type
            if type_i != type_j:
                continue  # type hard filter for fuzzy (non-exact) matches
            # token_set_ratio (not token_sort_ratio) so a superset phrase
            # like "Jane Doe's Platform Team" still scores highly against
            # "Platform Team" — this is exactly the spec's own motivating
            # case ("Mktg Dept" vs "Marketing Team").
            score = fuzz.token_set_ratio(key_i, key_j)
            if score >= config.ENTITY_FUZZY_AUTO_THRESHOLD:
                uf.union(ri, rj)
            elif score >= config.ENTITY_FUZZY_AMBIGUOUS_THRESHOLD:
                cache_key = _cache_key(mentions[ri].name, mentions[rj].name, type_i, type_j)
                if cache_key in cache:
                    if cache[cache_key]:
                        uf.union(ri, rj)
                elif use_llm_tiebreaker:
                    ambiguous_pairs.append((ri, rj))

    if ambiguous_pairs:
        client = get_client(project)
        model = project.active_model_for_extract()
        batch_size = 20
        decisions: list[bool] = []
        for start in range(0, len(ambiguous_pairs), batch_size):
            batch = ambiguous_pairs[start : start + batch_size]
            batch_mentions = [(mentions[i], mentions[j]) for i, j in batch]
            decisions.extend(asyncio.run(_llm_tiebreak_batch(client, model, batch_mentions)))
        for (i, j), same in zip(ambiguous_pairs, decisions):
            cache_key = _cache_key(mentions[i].name, mentions[j].name, mentions[i].type, mentions[j].type)
            cache[cache_key] = same
            if same:
                uf.union(i, j)
        _save_cache(project, cache)

    clusters: dict[int, list[int]] = {}
    for i in range(n):
        clusters.setdefault(uf.find(i), []).append(i)

    resolved: list[ResolvedEntity] = []
    for indices in clusters.values():
        cluster_mentions = [mentions[i] for i in indices]
        name_counts = Counter(m.name for m in cluster_mentions)
        canonical_name = name_counts.most_common(1)[0][0]
        aliases = sorted({m.name for m in cluster_mentions if m.name != canonical_name})
        entity_type = Counter(m.type for m in cluster_mentions).most_common(1)[0][0]
        description = next((m.description for m in cluster_mentions if m.description), "")
        resolved.append(
            ResolvedEntity(
                canonical_name=canonical_name,
                type=entity_type,
                description=description,
                aliases=aliases,
                mentions=cluster_mentions,
            )
        )
    return resolved
