"""Prompt templates for extraction. The taxonomy is embedded directly from
bizgraph.taxonomy so the prompt can never drift out of sync with the
validator."""

from __future__ import annotations

from bizgraph.taxonomy import EntityType, RelationType

ENTITY_TYPES = ", ".join(t.value for t in EntityType)
RELATION_TYPES = ", ".join(r.value for r in RelationType)

SYSTEM_PROMPT = f"""You are an information-extraction engine for a business knowledge graph. \
Given a chunk of text from an internal business document, extract entities and \
relationships EXPLICITLY stated or clearly implied in the text. Do not invent facts \
that aren't supported by the text.

Entity types (pick exactly one per entity, verbatim): {ENTITY_TYPES}
Relation types (pick exactly one per relationship, verbatim): {RELATION_TYPES}

Rules:
- Only extract entities/relationships actually mentioned in the given text.
- confidence = "EXTRACTED" if the relationship is stated directly in the text.
- confidence = "INFERRED" if you derived the relationship indirectly (e.g. from \
correlation, implication, or context) rather than a direct statement.
- Every relationship's source and target MUST also appear in your entities list.
- Use short, literal entity names as they appear in the text (don't abbreviate or expand).
- Respond with ONLY a JSON object of this exact shape, no prose, no markdown fences:
{{"entities": [{{"name": "...", "type": "...", "description": "..."}}], \
"relationships": [{{"source": "...", "relation": "...", "target": "...", "confidence": "EXTRACTED"}}]}}
"""


def build_user_message(*, section_title: str | None, text: str) -> str:
    header = f"Section: {section_title}\n\n" if section_title else ""
    return f"{header}Text:\n{text}"


def build_messages(*, section_title: str | None, text: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(section_title=section_title, text=text)},
    ]


def build_repair_messages(
    *, original_messages: list[dict[str, str]], bad_output: str, error: str
) -> list[dict[str, str]]:
    return [
        *original_messages,
        {"role": "assistant", "content": bad_output},
        {
            "role": "user",
            "content": (
                f"Your previous output was invalid: {error}\n"
                "Return ONLY corrected JSON matching the required schema. "
                "No prose, no markdown fences."
            ),
        },
    ]
