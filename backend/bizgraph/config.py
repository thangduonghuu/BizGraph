"""All environment-configurable knobs live here — nothing else in the
codebase should call os.environ directly, so every default is discoverable
in one place.
"""

import os
from pathlib import Path

# --- Paths -------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("BIZGRAPH_DATA_DIR", BACKEND_DIR / "data"))
UPLOADS_DIR = DATA_DIR / "uploads"
CHUNKS_DIR = DATA_DIR / "chunks"
EXTRACTIONS_DIR = DATA_DIR / "extractions"
MANIFEST_PATH = DATA_DIR / "manifest.json"
GRAPH_PATH = DATA_DIR / "graph.json"
RESOLUTION_CACHE_PATH = DATA_DIR / "resolution_cache.json"
EMBEDDINGS_PATH = DATA_DIR / "embeddings.json"


def ensure_data_dirs() -> None:
    for d in (DATA_DIR, UPLOADS_DIR, CHUNKS_DIR, EXTRACTIONS_DIR):
        d.mkdir(parents=True, exist_ok=True)


# --- Ollama --------------------------------------------------------------
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
# Same local model for both extraction and chat by default (qwen3:8b is
# already pulled) — override independently if a faster/bigger model is
# available. Never auto-pulled by this codebase.
OLLAMA_EXTRACT_MODEL = os.environ.get("OLLAMA_EXTRACT_MODEL", "qwen3:8b")
OLLAMA_CHAT_MODEL = os.environ.get("OLLAMA_CHAT_MODEL", "qwen3:8b")
OLLAMA_EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_MAX_RETRIES = int(os.environ.get("OLLAMA_MAX_RETRIES", "2"))
OLLAMA_CONCURRENCY = int(os.environ.get("OLLAMA_CONCURRENCY", "2"))
OLLAMA_NUM_CTX = int(os.environ.get("GRAPHIFY_OLLAMA_NUM_CTX", "4096"))
OLLAMA_TIMEOUT_SECONDS = float(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "240"))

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
