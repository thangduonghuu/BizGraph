"""All environment-configurable knobs live here — nothing else in the
codebase should call os.environ directly, so every default is discoverable
in one place.

Per-project paths (uploads/chunks/extractions/graph.json/etc.) live on
bizgraph.project.Project, not here — this module only holds truly global
settings (where the project registry lives, Ollama connection defaults,
tuning knobs) plus the legacy top-level paths used once by the
single-project-to-multi-project migration.
"""

import os
from pathlib import Path

# --- Paths -------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("BIZGRAPH_DATA_DIR", BACKEND_DIR / "data"))
PROJECTS_ROOT = DATA_DIR / "projects"
PROJECTS_REGISTRY_PATH = DATA_DIR / "projects.json"
SETTINGS_PATH = DATA_DIR / "settings.json"

# Legacy top-level layout (pre-multi-project). Only read by the one-time
# migration in bizgraph.project.load_projects() — never written to again
# once a project registry exists.
LEGACY_UPLOADS_DIR = DATA_DIR / "uploads"
LEGACY_CHUNKS_DIR = DATA_DIR / "chunks"
LEGACY_EXTRACTIONS_DIR = DATA_DIR / "extractions"
LEGACY_MANIFEST_PATH = DATA_DIR / "manifest.json"
LEGACY_GRAPH_PATH = DATA_DIR / "graph.json"
LEGACY_RESOLUTION_CACHE_PATH = DATA_DIR / "resolution_cache.json"
LEGACY_EMBEDDINGS_PATH = DATA_DIR / "embeddings.json"


def ensure_data_dirs() -> None:
    for d in (DATA_DIR, PROJECTS_ROOT):
        d.mkdir(parents=True, exist_ok=True)


# --- Ollama --------------------------------------------------------------
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
# Defaults for newly-created Ollama-provider projects (qwen3:8b is already
# pulled) — override independently per project, or via these env vars for
# the factory default. Never auto-pulled by this codebase.
OLLAMA_EXTRACT_MODEL = os.environ.get("OLLAMA_EXTRACT_MODEL", "qwen3:8b")
OLLAMA_CHAT_MODEL = os.environ.get("OLLAMA_CHAT_MODEL", "qwen3:8b")
OLLAMA_EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_MAX_RETRIES = int(os.environ.get("OLLAMA_MAX_RETRIES", "2"))
OLLAMA_CONCURRENCY = int(os.environ.get("OLLAMA_CONCURRENCY", "2"))
OLLAMA_NUM_CTX = int(os.environ.get("GRAPHIFY_OLLAMA_NUM_CTX", "4096"))
OLLAMA_TIMEOUT_SECONDS = float(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "240"))
# Passed as Ollama's `keep_alive` on every chat/embeddings call. "0" unloads
# the model from RAM the moment each call finishes (the default — this tool
# targets machines where Ollama shouldn't be left holding multi-GB models in
# memory between requests). Set to a duration like "5m" or "-1" (keep
# forever) to trade RAM for avoiding reload latency on back-to-back calls.
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "0")

# --- Qdrant (vector store for embedding-based retrieval) -----------------
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")

# --- Anthropic -----------------------------------------------------------
# API key is normally set via the Settings UI (stored in data/settings.json);
# this env var is only a fallback default when settings.json has none set.
ANTHROPIC_API_KEY_ENV_VAR = "ANTHROPIC_API_KEY"
# Default model for newly-created Anthropic-provider projects.
ANTHROPIC_DEFAULT_MODEL = os.environ.get("ANTHROPIC_DEFAULT_MODEL", "claude-opus-5")
ANTHROPIC_TIMEOUT_SECONDS = float(os.environ.get("ANTHROPIC_TIMEOUT_SECONDS", "120"))

# --- OCR -----------------------------------------------------------------
# Fallback for scanned/image-only PDF pages that have no extractable text
# layer. On by default — degrades gracefully (page skipped, matching pre-OCR
# behavior) if the `tesseract` binary isn't installed on the host.
OCR_ENABLED = os.environ.get("BIZGRAPH_OCR_ENABLED", "1") != "0"
OCR_DPI = int(os.environ.get("BIZGRAPH_OCR_DPI", "200"))
OCR_LANGUAGES = os.environ.get("BIZGRAPH_OCR_LANGUAGES", "eng")

# --- Chunking --------------------------------------------------------------
CHUNK_TARGET_TOKENS = int(os.environ.get("BIZGRAPH_CHUNK_TARGET_TOKENS", "700"))
CHUNK_OVERLAP_TOKENS = int(os.environ.get("BIZGRAPH_CHUNK_OVERLAP_TOKENS", "70"))

# --- Entity resolution ------------------------------------------------------
ENTITY_FUZZY_AUTO_THRESHOLD = float(os.environ.get("ENTITY_FUZZY_AUTO_THRESHOLD", "92"))
ENTITY_FUZZY_AMBIGUOUS_THRESHOLD = float(
    os.environ.get("ENTITY_FUZZY_AMBIGUOUS_THRESHOLD", "80")
)

# --- Query engine ------------------------------------------------------------
QUERY_HOP_DEPTH = int(os.environ.get("QUERY_HOP_DEPTH", "2"))
QUERY_TOP_K_SEEDS = int(os.environ.get("QUERY_TOP_K_SEEDS", "8"))
QUERY_MAX_SUBGRAPH_NODES = int(os.environ.get("QUERY_MAX_SUBGRAPH_NODES", "60"))
QUERY_SEED_MIN_SCORE = float(os.environ.get("QUERY_SEED_MIN_SCORE", "30"))

# --- API ---------------------------------------------------------------
API_HOST = os.environ.get("BIZGRAPH_API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("BIZGRAPH_API_PORT", "8000"))
