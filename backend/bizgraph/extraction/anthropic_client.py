"""Anthropic backend for extraction/chat, implementing the same informal
LLMClient shape as OllamaClient (health/chat_json/chat_stream/embed) so the
rest of the pipeline (extractor, resolve, community, retrieval, answer,
engine) can call either provider identically via client_factory.get_client().

Uses the official `anthropic` SDK (never raw HTTP) per Anthropic's own
integration guidance. Current-generation models (Claude Opus 5 and other
2026-era models) reject temperature/top_p/top_k entirely, so those are
never sent — prompting is the only steering lever here, matching the
Ollama side's use of temperature only for its own (still-supported) models.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import anthropic

from bizgraph import config


class AnthropicNotConfigured(RuntimeError):
    """Raised when a project is set to the Anthropic provider but no API
    key has been configured yet (Settings UI or ANTHROPIC_API_KEY)."""


# JSON schema for the extraction contract (see extraction/schema.py's
# RawExtraction) — structured outputs guarantee the response matches this
# shape exactly, so no repair-retry loop is needed on this provider the
# way it is for Ollama's plain-prompted JSON mode. Kept simple (no nested
# $ref, no numeric/length constraints) since those aren't supported by
# Claude's structured-output schema subset.
EXTRACTION_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "type": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["name", "type", "description"],
                "additionalProperties": False,
            },
        },
        "relationships": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source": {"type": "string"},
                    "relation": {"type": "string"},
                    "target": {"type": "string"},
                    "confidence": {"type": "string"},
                },
                "required": ["source", "relation", "target", "confidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["entities", "relationships"],
    "additionalProperties": False,
}


def _split_system(messages: list[dict[str, str]]) -> tuple[str | None, list[dict[str, str]]]:
    """Anthropic's API takes `system` as a separate top-level parameter,
    not as a message with role="system" — split it out of our
    Ollama-shaped message list."""
    if messages and messages[0].get("role") == "system":
        return messages[0]["content"], messages[1:]
    return None, messages


class AnthropicClient:
    def __init__(self, api_key: str | None):
        self._api_key = api_key
        self._client = anthropic.AsyncAnthropic(api_key=api_key) if api_key else None

    async def health(self) -> dict:
        if not self._api_key:
            return {"reachable": False, "models": [], "error": "No Anthropic API key configured"}
        # No cheap "is this key valid" call worth making on every health
        # check — key presence is the signal; a bad key surfaces as a
        # clear AuthenticationError on the first real request instead.
        return {"reachable": True, "models": [config.ANTHROPIC_DEFAULT_MODEL]}

    async def has_model(self, model: str) -> bool:
        return self._api_key is not None

    def _require_client(self) -> anthropic.AsyncAnthropic:
        if self._client is None:
            raise AnthropicNotConfigured(
                "This project uses the Anthropic provider, but no API key is configured. "
                "Add one in Settings."
            )
        return self._client

    async def chat_json(
        self, *, model: str, messages: list[dict[str, str]], temperature: float = 0.1
    ) -> str:
        client = self._require_client()
        system, rest = _split_system(messages)
        response = await client.messages.create(
            model=model,
            max_tokens=2048,
            system=system if system else anthropic.omit,
            messages=rest,
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": EXTRACTION_JSON_SCHEMA},
            },
            timeout=config.ANTHROPIC_TIMEOUT_SECONDS,
        )
        return "".join(block.text for block in response.content if block.type == "text")

    async def chat_stream(
        self, *, model: str, messages: list[dict[str, str]], temperature: float = 0.3
    ) -> AsyncIterator[str]:
        client = self._require_client()
        system, rest = _split_system(messages)
        async with client.messages.stream(
            model=model,
            max_tokens=4096,
            system=system if system else anthropic.omit,
            messages=rest,
            timeout=config.ANTHROPIC_TIMEOUT_SECONDS,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def embed(self, *, model: str, text: str) -> list[float]:
        raise NotImplementedError(
            "Anthropic has no embeddings endpoint — retrieval falls back to keyword/fuzzy matching "
            "for Anthropic-provider projects."
        )
