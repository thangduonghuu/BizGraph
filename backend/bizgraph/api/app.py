"""FastAPI app factory. The frontend runs as a separate Vite dev server
(proxying /api to this backend) — this app only serves the API."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from bizgraph import config, settings
from bizgraph.api.routes import documents, graph, projects, query
from bizgraph.api.routes import settings as settings_routes
from bizgraph.extraction.ollama_client import OllamaClient


def create_app() -> FastAPI:
    app = FastAPI(title="BizGraph API", version="0.1.0")

    # Permissive CORS for local dev (Vite's dev server proxy makes this
    # unnecessary in the common case, but this keeps direct-port access
    # working too — everything still stays on localhost).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(projects.router, prefix="/api")
    app.include_router(settings_routes.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(graph.router, prefix="/api")
    app.include_router(query.router, prefix="/api")

    @app.get("/api/health")
    async def health() -> dict:
        client = OllamaClient()
        ollama_health = await client.health()
        return {
            "ollama_reachable": ollama_health["reachable"],
            "extract_model": config.OLLAMA_EXTRACT_MODEL,
            "chat_model": config.OLLAMA_CHAT_MODEL,
            "extract_model_available": config.OLLAMA_EXTRACT_MODEL in ollama_health.get("models", []),
            "chat_model_available": config.OLLAMA_CHAT_MODEL in ollama_health.get("models", []),
            "anthropic_api_key_set": settings.anthropic_key_is_set(),
        }

    @app.on_event("startup")
    async def _startup() -> None:
        config.ensure_data_dirs()

    return app


app = create_app()
