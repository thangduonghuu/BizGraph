"""Builder tests use hand-crafted extraction JSON (no Ollama calls) so the
merge/dedupe/community/stats logic can be verified without a running model."""

import orjson


def _write_extraction(extractions_dir, doc_id, chunks):
    (extractions_dir / f"{doc_id}.json").write_bytes(
        orjson.dumps({"doc_id": doc_id, "model": "test", "extracted_at": "now", "chunks": chunks, "failed_chunk_ids": []})
    )


def test_build_graph_merges_cross_document_entity_and_dedupes_edges(project):
    from bizgraph.graph.builder import build_graph

    _write_extraction(
        project.extractions_dir,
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
        project.extractions_dir,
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

    graph = build_graph(project, use_llm_tiebreaker=False, label_with_llm=False)

    assert graph.stats.node_count == 2
    assert graph.stats.edge_count == 1  # deduped across the two docs
    edge = graph.edges[0]
    assert edge.weight == 2
    assert len(edge.provenance) == 2
    assert {p.doc_id for p in edge.provenance} == {"doc1", "doc2"}

    jane = next(n for n in graph.nodes if n.canonical_name == "Jane Doe")
    assert jane.degree == 1
    assert len(jane.mentions) == 2


def test_build_graph_computes_isolated_nodes(project):
    from bizgraph.graph.builder import build_graph

    _write_extraction(
        project.extractions_dir,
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
    graph = build_graph(project, use_llm_tiebreaker=False, label_with_llm=False)
    assert graph.stats.node_count == 1
    assert graph.stats.isolated_nodes == [graph.nodes[0].id]
