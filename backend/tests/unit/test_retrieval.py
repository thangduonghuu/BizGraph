from bizgraph.graph.models import Edge, Graph, GraphStats, Node
from bizgraph.query.retrieval import _fuzzy_seed_nodes, expand_subgraph, find_best_node_match, shortest_path_nodes


def _make_graph() -> Graph:
    nodes = [
        Node(id="n_a", canonical_name="Jane Doe", type="Person", degree=2),
        Node(id="n_b", canonical_name="Platform Team", type="Team", degree=2),
        Node(id="n_c", canonical_name="Core API", type="Product", degree=2),
        Node(id="n_d", canonical_name="Data Team", type="Team", degree=1),
        Node(id="n_e", canonical_name="Isolated Metric", type="Metric", degree=0),
    ]
    edges = [
        Edge(id="e1", source="n_a", target="n_b", relation="owns", confidence="EXTRACTED"),
        Edge(id="e2", source="n_b", target="n_c", relation="produces", confidence="EXTRACTED"),
        Edge(id="e3", source="n_d", target="n_c", relation="depends_on", confidence="INFERRED"),
    ]
    return Graph(generated_at="now", stats=GraphStats(), nodes=nodes, edges=edges)


def test_expand_subgraph_respects_hop_depth():
    graph = _make_graph()
    nodes, edges, truncated = expand_subgraph(graph, ["n_a"], hop_depth=1, max_nodes=60)
    ids = {n.id for n in nodes}
    assert ids == {"n_a", "n_b"}
    assert not truncated

    nodes2, _, _ = expand_subgraph(graph, ["n_a"], hop_depth=2, max_nodes=60)
    ids2 = {n.id for n in nodes2}
    assert ids2 == {"n_a", "n_b", "n_c"}


def test_expand_subgraph_truncates_and_prioritizes_seeds():
    graph = _make_graph()
    nodes, _, truncated = expand_subgraph(graph, ["n_a"], hop_depth=2, max_nodes=2)
    assert truncated
    assert len(nodes) == 2
    assert any(n.id == "n_a" for n in nodes)


def test_shortest_path_nodes_finds_path():
    graph = _make_graph()
    path = shortest_path_nodes(graph, "n_a", "n_c")
    assert path == ["n_a", "n_b", "n_c"]


def test_shortest_path_nodes_returns_none_when_disconnected():
    graph = _make_graph()
    path = shortest_path_nodes(graph, "n_a", "n_e")
    assert path is None


def test_shortest_path_nodes_respects_max_length():
    graph = _make_graph()
    path = shortest_path_nodes(graph, "n_a", "n_c", max_length=1)
    assert path is None


def test_find_best_node_match_exact_and_alias():
    graph = _make_graph()
    graph.nodes[0].aliases = ["J. Doe"]
    assert find_best_node_match(graph, "Jane Doe").id == "n_a"
    assert find_best_node_match(graph, "J. Doe").id == "n_a"
    assert find_best_node_match(graph, "jane doe").id == "n_a"


def test_find_best_node_match_fuzzy_fallback():
    graph = _make_graph()
    match = find_best_node_match(graph, "Platfrm Team")  # typo
    assert match is not None
    assert match.id == "n_b"


def test_find_best_node_match_no_match_returns_none():
    graph = _make_graph()
    assert find_best_node_match(graph, "Completely Unrelated Thing") is None


def test_fuzzy_seed_nodes_ranks_relevant_node_higher():
    graph = _make_graph()
    results = _fuzzy_seed_nodes(graph, "Who owns the Core API?", top_k=5)
    top_ids = [r[0] for r in results[:2]]
    assert "n_c" in top_ids
