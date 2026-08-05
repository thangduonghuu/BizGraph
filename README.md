# BizGraph — Business Knowledge Graph Assistant

Ingests business documents (PDF, PPTX, XLSX, DOCX, CSV, TXT/MD) into one or more
**projects**, extracts entities and relationships with a local Ollama model or
Anthropic's API (your choice, per project), builds a queryable knowledge graph, and
provides a chat + interactive graph UI to explore it.

See `business-knowledge-graph-spec.md` for the full design spec.

## Tech stack

| Layer | Tools | Notes |
|---|---|---|
| **Backend** | Python 3.12, FastAPI, Uvicorn | REST + Server-Sent Events API; also the same code path the CLI (`typer`) calls directly — no duplicated logic between the two. |
| **Document parsing** | PyMuPDF (PDF), `python-pptx`, `openpyxl`, `python-docx` | One parser per format, normalized into a common chunk model. Scanned/image-only PDF pages fall back to OCR (`pytesseract` + the `tesseract` binary) instead of being skipped. |
| **LLM providers** | Ollama (local, default) or Anthropic API (cloud, opt-in per project) | Both implement the same `chat_json`/`chat_stream`/`embed` interface — the rest of the pipeline is provider-agnostic. Anthropic uses the official `anthropic` SDK with native structured outputs; no cloud calls happen unless a project is explicitly set to that provider. |
| **Entity resolution** | `rapidfuzz` (fuzzy match) + LLM tiebreaker for ambiguous pairs | Cheap heuristics first, model calls only when genuinely ambiguous, cached to disk. |
| **Graph / community detection** | `networkx` + `python-louvain` | Louvain clustering (the install-friction-free substitute for Leiden/`python-igraph`), plus a small LLM call per cluster for a human-readable label. |
| **"Database"** | Plain JSON files, no DB server | Each project gets its own `graph.json`, `manifest.json`, and per-document chunk/extraction files — see [Data layout](#data-layout). Portable, diffable, and easy to inspect by hand. |
| **Vector store** | [Qdrant](https://qdrant.tech/) | One collection per project (`bizgraph_<project_id>`), one point per graph node. Only used for embedding-based retrieval (see [Data residency](#data-residency)) — runs locally, nothing sent off-machine. Browse it at `http://localhost:6333/dashboard`. |
| **Frontend** | React 19 + TypeScript, Vite, `react-router-dom`, `@tanstack/react-query`, `react-force-graph-2d`, Tailwind CSS v4, `lucide-react` | A sidebar app shell for multi-project navigation, a chat panel, and a force-directed graph viewer that shares state with the chat (click a citation → highlights the subgraph that answered it). App logo/favicon and `lucide-react` icons throughout the UI. |
| **Containers** | Docker + Docker Compose | See [Running with Docker](#running-with-docker) below. |

## Prerequisites (running without Docker)

- Python 3.12 (`brew install python@3.12`)
- Node 18+
- `tesseract` (`brew install tesseract` / `apt-get install tesseract-ocr`) for OCR on
  scanned/image-only PDF pages. Optional — if it's not installed, those pages are
  skipped instead of erroring, same as before OCR support existed. Included
  automatically in the Docker image.
- [Ollama](https://ollama.com) running locally, with a model pulled, if you want to use the local provider:
  ```
  ollama pull qwen3:8b
  ```
  (Any Ollama model works — set per project in Settings, or via `OLLAMA_EXTRACT_MODEL` /
  `OLLAMA_CHAT_MODEL` for the factory default. Nothing in this project auto-pulls a model.)
- An [Anthropic API key](https://console.anthropic.com/) if you want to use the cloud
  provider for any project — entered once in the app's Settings page, not required at
  install time.
- [Qdrant](https://qdrant.tech/) running locally, only needed if you want embedding-based
  retrieval to actually kick in (see [Data residency](#data-residency)) — without it,
  retrieval just falls back to keyword/fuzzy matching, no error. Easiest way to run it is
  Docker, even outside the full Docker Compose setup:
  ```bash
  docker run -d --name bizgraph-qdrant -p 6333:6333 -v qdrant_data:/qdrant/storage qdrant/qdrant
  ```
  Defaults to `http://localhost:6333` (`QDRANT_URL` env var to override).

## Backend setup

```bash
cd backend
python3.12 -m venv .venv
./.venv/bin/pip install -e ".[dev]"
./.venv/bin/bizgraph serve   # run the API on :8000
```

Generate the synthetic test fixtures (optional, for trying the pipeline without your
own documents):

```bash
./.venv/bin/python tests/fixtures/generate_fixtures.py
```

### CLI usage

Every project is identified by an ID; pass `--project <id>` or omit it when only one
project exists. `bizgraph project list` shows IDs.

```bash
./.venv/bin/bizgraph project create "Demo" --provider ollama   # or --provider anthropic
./.venv/bin/bizgraph project list
./.venv/bin/bizgraph ingest tests/fixtures/      # parse documents -> chunks
./.venv/bin/bizgraph extract --all               # LLM extraction -> entities/relationships
./.venv/bin/bizgraph build                       # merge into graph.json
./.venv/bin/bizgraph query "Who owns Product X?"
./.venv/bin/bizgraph explain "Jane Doe"
./.venv/bin/bizgraph path "Jane Doe" "Globex Inc"
./.venv/bin/bizgraph status                      # manifest table
./.venv/bin/bizgraph serve                       # run the API on :8000
```

`rebuild` re-ingests/re-extracts every document; `update` only reprocesses documents
whose content hash changed since the last successful build.

### Tests

```bash
./.venv/bin/pytest tests/ -q
```

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Opens on `http://localhost:5173`, proxying `/api` to the backend on `:8000` — run
`bizgraph serve` (backend, above) in another terminal first.

## Running with Docker

Requires [Docker](https://docs.docker.com/get-docker/) (Docker Desktop on Mac/Windows,
or Docker Engine + the Compose plugin on Linux) — includes `docker compose` already, no
separate install needed.

Builds and runs the backend (FastAPI), frontend (static React build served by nginx),
and Qdrant (vector store) as three containers via Docker Compose.

```bash
docker compose up -d --build
```

- Frontend: `http://localhost:8080`
- Backend API directly: `http://localhost:8000`
- Qdrant dashboard: `http://localhost:6333/dashboard`

The backend reaches an Ollama instance running on your host machine via
`host.docker.internal` (already wired up in `docker-compose.yml` for Docker Desktop,
Colima, and Linux Docker Engine alike) — you don't need Ollama inside a container.
Anthropic works the same as outside Docker: add the key once in the app's Settings page.

Project data (uploads, chunks, extractions, `graph.json`) persists in a named Docker
volume (`backend_data`) across restarts. If you'd rather have that data land in
`backend/data/` on your host so you can inspect it directly, switch the bind mount
commented in `docker-compose.yml` — just note that some VM-backed Docker setups
(e.g. Colima with `mountType: sshfs`) have real permission/consistency bugs on
bind-mounted files; switch Colima to `virtiofs` (`colima start --mount-type virtiofs`)
if you hit `PermissionError`s after doing this.

```bash
docker compose down            # stop
docker compose logs -f backend # tail logs
```

## Data residency

All parsing happens locally, always. For a project set to the **Ollama** provider (the
default for every new project), all model inference — extraction, entity-resolution
tiebreaking, community labeling, chat — goes through the local Ollama HTTP API
(`OLLAMA_BASE_URL`, default `http://localhost:11434`); nothing is sent to any other
host. For a project explicitly set to the **Anthropic** provider, document content and
questions for *that project* are sent to Anthropic's API — this is opt-in per project,
never a silent default, and shown in that project's Settings.

Retrieval defaults to keyword/fuzzy matching. For Ollama-provider projects it upgrades
to embeddings automatically only if `nomic-embed-text` (or your configured
`OLLAMA_EMBED_MODEL`) is already pulled — never auto-pulled. Anthropic has no
embeddings endpoint, so Anthropic-provider projects always use keyword/fuzzy retrieval.
When embeddings are on, the vectors themselves live in a local Qdrant instance
(`QDRANT_URL`, default `http://localhost:6333`) — same data-residency guarantee as
everything else: nothing leaves the machine.

## Data layout

Everything lives under `backend/data/` (gitignored; or the `backend_data` Docker
volume when running in containers):

- `projects.json` — the project registry (id, name, provider, model config)
- `settings.json` — app-wide settings (currently just the Anthropic API key)
- `projects/<project_id>/` — one fully isolated tree per project:
  - `uploads/<doc_id>/` — original file bytes
  - `chunks/<doc_id>.json` — parsed chunks
  - `extractions/<doc_id>.json` — raw per-chunk LLM extraction output
  - `manifest.json` — document registry (hashes, status)
  - `resolution_cache.json` — cached entity-resolution LLM tiebreaker decisions
  - `graph.json` — the merged knowledge graph (single source of truth for the UI/CLI)

Node embeddings (used only when embedding-based retrieval is active) live outside this
tree entirely, in Qdrant — one collection per project (`bizgraph_<project_id>`), backed
by its own storage (the `qdrant_data` Docker volume, or wherever you point `-v` when
running it yourself).
