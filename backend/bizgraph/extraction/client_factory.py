"""Picks the LLM client for a project based on its configured provider.
Every call site that used to do `OllamaClient()` directly now goes through
here instead, keeping provider selection in one place."""

from __future__ import annotations

from typing import Union

from bizgraph import settings
from bizgraph.extraction.anthropic_client import AnthropicClient
from bizgraph.extraction.ollama_client import OllamaClient
from bizgraph.project import Project

LLMClient = Union[OllamaClient, AnthropicClient]


def get_client(project: Project) -> LLMClient:
    if project.provider == "anthropic":
        return AnthropicClient(api_key=settings.get_anthropic_api_key())
    return OllamaClient()
