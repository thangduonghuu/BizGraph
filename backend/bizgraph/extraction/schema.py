"""Pydantic models for the model's raw JSON output, plus the
validate-and-repair pass that maps loose model output onto the fixed
taxonomy (bizgraph.taxonomy) rather than trusting the model to only ever
emit exact enum values.
"""

from __future__ import annotations

import json

from pydantic import BaseModel, ValidationError

from bizgraph.taxonomy import Confidence, normalize_entity_type, normalize_relation_type


class RawEntity(BaseModel):
    name: str
    type: str
    description: str = ""


class RawRelationship(BaseModel):
    source: str
    relation: str
    target: str
    confidence: str = Confidence.EXTRACTED.value


class RawExtraction(BaseModel):
    entities: list[RawEntity] = []
    relationships: list[RawRelationship] = []


class CleanEntity(BaseModel):
    name: str
    type: str  # EntityType.value
    description: str = ""


class CleanRelationship(BaseModel):
    source: str
    relation: str  # RelationType.value
    target: str
    confidence: str  # Confidence.value


class CleanExtraction(BaseModel):
    entities: list[CleanEntity]
    relationships: list[CleanRelationship]
    warnings: list[str] = []


class SchemaError(ValueError):
    """Raised on JSON parse or pydantic validation failure — the message
    is fed back to the model verbatim as a correction instruction."""


def parse_raw(content: str) -> RawExtraction:
    try:
        obj = json.loads(content)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"Invalid JSON: {exc}") from exc
    try:
        return RawExtraction.model_validate(obj)
    except ValidationError as exc:
        raise SchemaError(f"JSON did not match expected schema: {exc}") from exc


def clean_and_validate(raw: RawExtraction) -> CleanExtraction:
    """Map raw entity/relation type strings onto the fixed taxonomy.
    Unmapped entity types are dropped (with a warning) rather than failing
    the whole chunk; unmapped relations fall back to `mentions`. Entities
    referenced by a relationship but not present in this chunk's own
    entity list are dropped too, to avoid ghost nodes."""
    warnings: list[str] = []
    clean_entities: list[CleanEntity] = []
    known_names: set[str] = set()

    for e in raw.entities:
        etype = normalize_entity_type(e.type)
        if etype is None:
            warnings.append(f"Dropped entity '{e.name}': unmapped type '{e.type}'")
            continue
        name = e.name.strip()
        if not name:
            continue
        clean_entities.append(CleanEntity(name=name, type=etype.value, description=e.description))
        known_names.add(name.lower())

    clean_relationships: list[CleanRelationship] = []
    for r in raw.relationships:
        rtype = normalize_relation_type(r.relation)
        if rtype is None:
            warnings.append(f"Relation '{r.relation}' unmapped, falling back to 'mentions'")
            from bizgraph.taxonomy import RelationType

            rtype = RelationType.MENTIONS

        source = r.source.strip()
        target = r.target.strip()
        if not source or not target:
            continue
        if source.lower() not in known_names or target.lower() not in known_names:
            warnings.append(
                f"Dropped relationship {source!r} -{rtype.value}-> {target!r}: "
                "endpoint not found among this chunk's entities"
            )
            continue

        confidence = r.confidence.strip().upper()
        if confidence not in (Confidence.EXTRACTED.value, Confidence.INFERRED.value):
            confidence = Confidence.EXTRACTED.value

        clean_relationships.append(
            CleanRelationship(source=source, relation=rtype.value, target=target, confidence=confidence)
        )

    return CleanExtraction(entities=clean_entities, relationships=clean_relationships, warnings=warnings)
