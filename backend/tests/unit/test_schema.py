import pytest

from bizgraph.extraction.schema import SchemaError, clean_and_validate, parse_raw


def test_parse_raw_rejects_invalid_json():
    with pytest.raises(SchemaError):
        parse_raw("not json")


def test_clean_and_validate_maps_alias_types():
    raw = parse_raw(
        '{"entities": [{"name": "Jane", "type": "employee", "description": ""}, '
        '{"name": "Widget", "type": "software", "description": ""}], '
        '"relationships": [{"source": "Jane", "relation": "manages", "target": "Widget", "confidence": "EXTRACTED"}]}'
    )
    clean = clean_and_validate(raw)
    assert {e.type for e in clean.entities} == {"Person", "System"}
    assert clean.relationships[0].relation == "owns"


def test_clean_and_validate_drops_relationship_with_unknown_endpoint():
    raw = parse_raw(
        '{"entities": [{"name": "Jane", "type": "Person", "description": ""}], '
        '"relationships": [{"source": "Jane", "relation": "owns", "target": "Ghost", "confidence": "EXTRACTED"}]}'
    )
    clean = clean_and_validate(raw)
    assert clean.relationships == []
    assert any("Ghost" in w or "Dropped relationship" in w for w in clean.warnings)


def test_clean_and_validate_drops_unmapped_entity_type():
    raw = parse_raw(
        '{"entities": [{"name": "Mystery", "type": "Spaceship", "description": ""}], '
        '"relationships": []}'
    )
    clean = clean_and_validate(raw)
    assert clean.entities == []
    assert any("unmapped type" in w for w in clean.warnings)


def test_clean_and_validate_falls_back_unmapped_relation_to_mentions():
    raw = parse_raw(
        '{"entities": [{"name": "A", "type": "Person", "description": ""}, '
        '{"name": "B", "type": "Person", "description": ""}], '
        '"relationships": [{"source": "A", "relation": "hangs_out_with", "target": "B", "confidence": "EXTRACTED"}]}'
    )
    clean = clean_and_validate(raw)
    assert clean.relationships[0].relation == "mentions"
