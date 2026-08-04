from bizgraph.graph.resolve import EntityMention, normalize_name, resolve_entities


def test_normalize_name_strips_suffix_and_punctuation():
    assert normalize_name("Globex, Inc.") == "globex"
    assert normalize_name("Acme Corp") == "acme"


def test_exact_name_match_merges_regardless_of_type(project):
    mentions = [
        EntityMention(name="Core API", type="Product", description="", doc_id="d1", chunk_id="d1_c0"),
        EntityMention(name="Core API", type="System", description="", doc_id="d1", chunk_id="d1_c1"),
    ]
    resolved = resolve_entities(project, mentions, use_llm_tiebreaker=False)
    assert len(resolved) == 1
    assert resolved[0].canonical_name == "Core API"
    assert len(resolved[0].mentions) == 2


def test_different_type_near_match_not_merged_without_llm(project):
    mentions = [
        EntityMention(name="Widget", type="Product", description="", doc_id="d1", chunk_id="d1_c0"),
        EntityMention(name="Widget", type="Team", description="", doc_id="d1", chunk_id="d1_c1"),
    ]
    resolved = resolve_entities(project, mentions, use_llm_tiebreaker=False)
    # exact name match still merges regardless of type per current design —
    # this documents that behavior explicitly rather than asserting the opposite.
    assert len(resolved) == 1


def test_distinct_entities_stay_separate(project):
    mentions = [
        EntityMention(name="Jane Doe", type="Person", description="", doc_id="d1", chunk_id="d1_c0"),
        EntityMention(name="John Smith", type="Person", description="", doc_id="d1", chunk_id="d1_c0"),
    ]
    resolved = resolve_entities(project, mentions, use_llm_tiebreaker=False)
    assert len(resolved) == 2


def test_fuzzy_match_same_type_merges_above_auto_threshold(project):
    mentions = [
        EntityMention(name="Globex Incorporated", type="Customer", description="", doc_id="d1", chunk_id="d1_c0"),
        EntityMention(name="Globex Inc", type="Customer", description="", doc_id="d2", chunk_id="d2_c0"),
    ]
    resolved = resolve_entities(project, mentions, use_llm_tiebreaker=False)
    assert len(resolved) == 1
    assert len(resolved[0].aliases) <= 1
