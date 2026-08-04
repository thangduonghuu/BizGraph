"""Fixed vocabularies for entity/relation extraction.

The LLM is instructed to pick from these lists rather than invent labels,
so the graph stays consistent across documents and models. This module is
the single source of truth — the extraction prompt, pydantic schema, and
UI filters all derive from it.
"""

from enum import Enum


class EntityType(str, Enum):
    PERSON = "Person"
    TEAM = "Team"
    PRODUCT = "Product"
    CUSTOMER = "Customer"
    METRIC = "Metric"
    PROCESS = "Process"
    SYSTEM = "System"
    DECISION = "Decision"
    RISK = "Risk"
    DOCUMENT = "Document"


class RelationType(str, Enum):
    OWNS = "owns"
    DEPENDS_ON = "depends_on"
    REPORTS_TO = "reports_to"
    PRODUCES = "produces"
    USES = "uses"
    CAUSES = "causes"
    MENTIONS = "mentions"
    COMPETES_WITH = "competes_with"


class Confidence(str, Enum):
    EXTRACTED = "EXTRACTED"
    INFERRED = "INFERRED"


# Cheap alias normalization for model output that's close but not exact.
# Applied before falling back to dropping an entity / MENTIONS relation.
ENTITY_TYPE_ALIASES: dict[str, EntityType] = {
    "employee": EntityType.PERSON,
    "staff": EntityType.PERSON,
    "individual": EntityType.PERSON,
    "department": EntityType.TEAM,
    "group": EntityType.TEAM,
    "org": EntityType.TEAM,
    "organization": EntityType.TEAM,
    "client": EntityType.CUSTOMER,
    "account": EntityType.CUSTOMER,
    "software": EntityType.SYSTEM,
    "tool": EntityType.SYSTEM,
    "platform": EntityType.SYSTEM,
    "service": EntityType.SYSTEM,
    "kpi": EntityType.METRIC,
    "workflow": EntityType.PROCESS,
    "procedure": EntityType.PROCESS,
    "issue": EntityType.RISK,
    "threat": EntityType.RISK,
    "doc": EntityType.DOCUMENT,
    "file": EntityType.DOCUMENT,
}

RELATION_ALIASES: dict[str, RelationType] = {
    "owned_by": RelationType.OWNS,
    "manages": RelationType.OWNS,
    "managed_by": RelationType.OWNS,
    "leads": RelationType.OWNS,
    "requires": RelationType.DEPENDS_ON,
    "relies_on": RelationType.DEPENDS_ON,
    "reports": RelationType.REPORTS_TO,
    "manager_of": RelationType.REPORTS_TO,
    "builds": RelationType.PRODUCES,
    "creates": RelationType.PRODUCES,
    "makes": RelationType.PRODUCES,
    "utilizes": RelationType.USES,
    "leverages": RelationType.USES,
    "causes_by": RelationType.CAUSES,
    "caused_by": RelationType.CAUSES,
    "leads_to": RelationType.CAUSES,
    "correlated_with": RelationType.CAUSES,
    "references": RelationType.MENTIONS,
    "related_to": RelationType.MENTIONS,
    "competitor_of": RelationType.COMPETES_WITH,
    "competes_against": RelationType.COMPETES_WITH,
}


def normalize_entity_type(raw: str) -> EntityType | None:
    raw_norm = raw.strip().lower().replace(" ", "_")
    for member in EntityType:
        if member.value.lower() == raw_norm or member.name.lower() == raw_norm:
            return member
    return ENTITY_TYPE_ALIASES.get(raw_norm)


def normalize_relation_type(raw: str) -> RelationType | None:
    raw_norm = raw.strip().lower().replace(" ", "_").replace("-", "_")
    for member in RelationType:
        if member.value == raw_norm or member.name.lower() == raw_norm:
            return member
    return RELATION_ALIASES.get(raw_norm)
