"""Thin async HTTP wrapper around the local Ollama API. Nothing in this
module ever talks to any host other than OLLAMA_BASE_URL — that's the
data-residency guarantee the whole project rests on.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx

from bizgraph import config


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or config.OLLAMA_BASE_URL).rstrip("/")

    async def health(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [m["name"] for m in data.get("models", [])]
                return {"reachable": True, "models": models}
        except httpx.HTTPError as exc:
            return {"reachable": False, "error": str(exc), "models": []}

    async def has_model(self, model: str) -> bool:
        health = await self.health()
        return model in health.get("models", [])

    async def chat_json(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.1,
        num_ctx: int = config.OLLAMA_NUM_CTX,
    ) -> str:
        """Non-streaming chat call constrained to JSON output. Returns the
        raw content string (caller is responsible for json.loads + schema
        validation, since repair-on-failure needs the raw text)."""
        payload = {
            "model": model,
            "format": "json",
            "stream": False,
            "options": {"temperature": temperature, "num_ctx": num_ctx},
            "messages": messages,
            "keep_alive": config.OLLAMA_KEEP_ALIVE,
        }
        async with httpx.AsyncClient(timeout=config.OLLAMA_TIMEOUT_SECONDS) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
        content = data.get("message", {}).get("content")
        if content is None:
            raise OllamaError(f"Unexpected Ollama response shape: {data!r}")
        return content

    async def chat_stream(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        num_ctx: int = config.OLLAMA_NUM_CTX,
    ) -> AsyncIterator[str]:
        """Streaming plain-text chat call — yields content deltas as they
        arrive, for the query engine's answer streaming."""
        payload = {
            "model": model,
            "stream": True,
            "options": {"temperature": temperature, "num_ctx": num_ctx},
            "messages": messages,
            "keep_alive": config.OLLAMA_KEEP_ALIVE,
        }
        async with httpx.AsyncClient(timeout=config.OLLAMA_TIMEOUT_SECONDS) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    import orjson

                    obj = orjson.loads(line)
                    delta = obj.get("message", {}).get("content", "")
                    if delta:
                        yield delta
                    if obj.get("done"):
                        break

    async def embed(self, *, model: str, text: str) -> list[float]:
        payload = {"model": model, "prompt": text, "keep_alive": config.OLLAMA_KEEP_ALIVE}
        async with httpx.AsyncClient(timeout=config.OLLAMA_TIMEOUT_SECONDS) as client:
            resp = await client.post(f"{self.base_url}/api/embeddings", json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data.get("embedding", [])
