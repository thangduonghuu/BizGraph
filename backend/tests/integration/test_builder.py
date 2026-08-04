"""Builder tests use hand-crafted extraction JSON (no Ollama calls) so the
merge/dedupe/community/stats logic can be verified without a running model."""

import orjson
import pytest

from bizgraph import config


@pytest.fixture
def isolated_data_dir(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    extractions_dir = data_dir / "extractions"
    extractions_dir.mkdir(parents=True)
    monkeypatch.setattr(config, "DATA_DIR", data_dir)
    monkeypatch.setattr(config, "EXTRACTIONS_DIR", extractions_dir)
    monkeypatch.setattr(config, "GRAPH_PATH", data_dir / "graph.json")
    monkeypatch.setattr(config, "RESOLUTION_CACHE_PATH", data_dir / "resolution_cache.json")
    return data_dir


def _write_extraction(extractions_dir, doc_id, chunks):
    (extractions_dir / f"{doc_id}.json").write_bytes(
        orjson.dumps({"doc_id": doc_id, "model": "test", "extracted_at": "now", "chunks": chunks, "failed_chunk_ids": []})
    )


def test_build_graph_merges_cross_document_entity_and_dedupes_edges(isolated_data_dir):
    from bizgraph.graph.builder import build_graph

    extractions_dir = isolated_data_dir / "extractions"

    _write_extraction(
        extractions_dir,
        "doc1",
        [
            {
                "chunk_id": "doc1_c0",
                "entities": [
                    {"name": "Jane Doe", "type": "Person", "description": "VP Eng"},
                    {"name": "Platform Team", "type": "Team", "description": ""},
                ],
                "relationships": [
                    {"source": "Jane Doe", "relation": "owns", "target": "Platform Team", "confidence": "EXTRACTED"}
                ],
                "warnings": [],
                "retries": 0,
                "failed": False,
            }
        ],
    )
    _write_extraction(
        extractions_dir,
        "doc2",
        [
            {
                "chunk_id": "doc2_c0",
                "entities": [
                    {"name": "Jane Doe", "type": "Person", "description": ""},
                    {"name": "Platform Team", "type": "Team", "description": ""},
                ],
                "relationships": [
                    {"source": "Jane Doe", "relation": "owns", "target": "Platform Team", "confidence": "EXTRACTED"}
                ],
                "warnings": [],
                "retries": 0,
                "failed": False,
            }
        ],
    )

    graph = build_graph(use_llm_tiebreaker=False, label_with_llm=False)

    assert graph.stats.node_count == 2
    assert graph.stats.edge_count == 1  # deduped across the two docs
    edge = graph.edges[0]
    assert edge.weight == 2
    assert len(edge.provenance) == 2
    assert {p.doc_id for p in edge.provenance} == {"doc1", "doc2"}

    jane = next(n for n in graph.nodes if n.canonical_name == "Jane Doe")
    assert jane.degree == 1
    assert len(jane.mentions) == 2


def test_build_graph_computes_isolated_nodes(isolated_data_dir):
    from bizgraph.graph.builder import build_graph

    extractions_dir = isolated_data_dir / "extractions"
    _write_extraction(
        extractions_dir,
        "doc1",
        [
            {
                "chunk_id": "doc1_c0",
                "entities": [
                    {"name": "Lonely Metric", "type": "Metric", "description": ""},
                ],
                "relationships": [],
                "warnings": [],
                "retries": 0,
                "failed": False,
            }
        ],
    )
    graph = build_graph(use_llm_tiebreaker=False, label_with_llm=False)
    assert graph.stats.node_count == 1
    assert graph.stats.isolated_nodes == [graph.nodes[0].id]
