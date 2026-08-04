# BizGraph — Business Knowledge Graph Assistant

Ingests business documents (PDF, PPTX, XLSX, DOCX, CSV, TXT/MD), extracts entities and
relationships with a **local Ollama model**, builds a queryable knowledge graph, and
provides a chat + interactive graph UI to explore it — entirely on local hardware, no
cloud API calls.

See `business-knowledge-graph-spec.md` for the full design spec.

## Prerequisites

- Python 3.12 (`brew install python@3.12`)
- Node 18+
- [Ollama](https://ollama.com) running locally, with a model pulled:
  ```
  ollama pull qwen3:8b
  ```
  (Any Ollama model works — set `OLLAMA_EXTRACT_MODEL` / `OLLAMA_CHAT_MODEL` to override.
  Nothing in this project auto-pulls a model.)

## Backend setup

```bash
cd backend
python3.12 -m venv .venv
./.venv/bin/pip install -e ".[dev]"
```

Generate the synthetic test fixtures (optional, for trying the pipeline without your
own documents):

```bash
./.venv/bin/python tests/fixtures/generate_fixtures.py
```

### CLI usage

```bash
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
`bizgraph serve` in another terminal first.

## Data residency

All parsing happens locally. All model inference (extraction, entity-resolution
tiebreaking, community labeling, chat) goes through the local Ollama HTTP API
(`OLLAMA_BASE_URL`, default `http://localhost:11434`) — nothing is sent to any other
host. Retrieval defaults to keyword/fuzzy matching and only uses embeddings if
`nomic-embed-text` (or your configured `OLLAMA_EMBED_MODEL`) is already pulled; it is
never auto-pulled.

## Data layout

Everything lives under `backend/data/` (gitignored):

- `uploads/<doc_id>/` — original file bytes
- `chunks/<doc_id>.json` — parsed chunks
- `extractions/<doc_id>.json` — raw per-chunk LLM extraction output
- `manifest.json` — document registry (hashes, status)
- `resolution_cache.json` — cached entity-resolution LLM tiebreaker decisions
- `graph.json` — the merged knowledge graph (single source of truth for the UI/CLI)
