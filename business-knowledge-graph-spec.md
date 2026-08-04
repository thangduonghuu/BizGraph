# Project Spec: Business Knowledge Graph Assistant

## 1. One-line pitch
A tool that ingests business documents in any format (PDF, PPTX, XLSX, DOCX, etc.), uses a **local LLM served via Ollama** to extract entities and relationships from them, builds a queryable knowledge graph, and gives the user a chat UI (plus an interactive graph viewer) to ask questions about the business at any time — entirely on local hardware, no external API calls, no data leaving the machine.

This is the same core pattern as [Graphify](https://github.com/Graphify-Labs/graphify) (codebase → knowledge graph → query), adapted from "understand a codebase" to "understand a business," and using Graphify's `--backend ollama` mode as the reference for local-only operation.

---

## 2. Goals

- Accept mixed-format document uploads: PDF, PPTX, XLSX, DOCX, CSV, TXT/MD, images (optional OCR).
- Use a **local LLM via Ollama** (no cloud API, no external calls) to extract business entities (people, teams, products, customers, metrics, processes, systems, decisions, risks) and the relationships between them (owns, depends_on, reports_to, produces, uses, causes, mentioned_in, etc.).
- Merge entities that appear across multiple documents into a single graph (entity resolution).
- Persist the graph so it can be queried repeatedly without re-reading all documents.
- Provide a chat interface where the user asks natural-language questions and gets answers grounded in the graph, with citations back to source documents.
- Provide an interactive graph visualization (like Graphify's `graph.html`) so the user can explore nodes/edges directly, not just chat.
- Every relationship should be tagged `EXTRACTED` (explicit in the source) or `INFERRED` (derived by the system), so the user can trust what's real vs. what's a guess.
- **Data residency**: nothing in a document — text, entities, or the resulting graph — should ever be sent outside the local machine/network. All model inference (extraction and chat) runs through a local Ollama instance.

## 3. Non-goals (for v1)
- Real-time/streaming ingestion (start with batch upload + rebuild/update).
- Multi-tenant auth/permissions system (single user or single team to start).
- Fine-tuning a custom model — use an off-the-shelf model pulled through Ollama.
- Any cloud LLM backend (Anthropic, OpenAI, Gemini, etc.) — Ollama is the only supported backend for this build.

---

## 4. Architecture

```
┌──────────────┐     ┌───────────────┐     ┌────────────────┐     ┌───────────────┐
│  Ingestion    │ --> │  Extraction    │ --> │  Graph Builder  │ --> │  Graph Store   │
│  (parsers)    │     │  (LLM calls)   │     │  (merge/resolve)│     │  (DB/JSON)     │
└──────────────┘     └───────────────┘     └────────────────┘     └───────┬───────┘
                                                                            │
                                                        ┌───────────────────┴───────────────────┐
                                                        │                                         │
                                                ┌───────▼────────┐                      ┌─────────▼─────────┐
                                                │  Query Engine    │                      │  Graph Viz UI       │
                                                │  (scoped retrieval│                     │  (force-directed,   │
                                                │  + LLM answer)   │                      │  clickable, filter) │
                                                └───────┬────────┘                      └─────────────────────┘
                                                        │
                                                ┌───────▼────────┐
                                                │  Chat UI          │
                                                └────────────────┘
```

### 4.1 Ingestion layer
- One parser per format, all normalizing into a common `Document -> Section -> Chunk` structure with metadata (source file, page/slide/sheet, position).
  - PDF: text extraction + OCR fallback for scanned pages
  - PPTX: slide text, speaker notes, slide order
  - XLSX: sheet/table data, headers, named ranges (treat each sheet as a mini "document")
  - DOCX: text with heading hierarchy preserved
  - CSV/TXT/MD: direct text ingestion
- Output: chunked text with stable IDs, small enough for LLM context windows, large enough to preserve context (e.g., ~500–1500 tokens per chunk, with overlap).

### 4.2 Extraction layer (the AI part)
- For each chunk, call the local **Ollama** model (via its HTTP API, `OLLAMA_BASE_URL`, default `http://localhost:11434`) with a structured-output prompt that returns:
  - Entities: `{ name, type, description, source_chunk_id }`
  - Relationships: `{ source, relation, target, confidence: EXTRACTED|INFERRED, source_chunk_id }`
- Use Ollama's `format: "json"` mode (or a grammar/schema-constrained wrapper like `outlines`) rather than plain prompting, since smaller local models are more prone to malformed or inconsistent JSON than hosted frontier models.
- Use a fixed taxonomy of entity types (Person, Team, Product, Customer, Metric, Process, System, Decision, Risk, Document) and relation types (owns, depends_on, reports_to, produces, uses, causes, mentions, competes_with) to keep the graph consistent — let the model pick from this list rather than inventing arbitrary labels.
- **Model choice matters more here than with a hosted API.** Recommended starting points, pick based on available VRAM:
  - 8-12GB VRAM: `qwen2.5:14b` or `mistral-small`
  - 24GB+ VRAM: `qwen2.5:32b` (generally strong at structured extraction)
  - 48GB+ VRAM / multi-GPU: `llama3.1:70b`
  - Always test extraction quality on a handful of real documents before committing to a model — under-15B models frequently miss entities or invent relation types outside the taxonomy.
- Chunk size should be tuned to the model's usable context window (local models often have smaller effective context than advertised) — start smaller (~500-800 tokens) and widen only if quality holds up.
- Batch/parallelize calls per chunk, but note that local inference is throughput-limited by your GPU rather than API rate limits — `GRAPHIFY_OLLAMA_NUM_CTX`-style context sizing and concurrency should be configurable and tuned to hardware, not maxed out by default.

### 4.3 Graph builder
- Entity resolution: merge nodes that refer to the same real-world thing across documents (e.g., "Mktg Dept" and "Marketing Team"). Start with a cheap heuristic pass (normalization, fuzzy string match) and fall back to an LLM tiebreaker only for ambiguous pairs.
- Deduplicate edges, keep provenance (which document/chunk each edge came from).
- Run community detection (e.g., Leiden algorithm) to auto-cluster the graph into subsystems (e.g., "Sales", "Product Roadmap", "Finance") and label each cluster.
- Compute simple graph stats: most-connected nodes ("god nodes"), isolated nodes, cross-cluster bridges (often the most interesting business insights).

### 4.4 Graph store
- v1: a single `graph.json` (nodes + edges + metadata) is enough and keeps things simple and portable.
- v2 (if scale demands it): Neo4j or FalkorDB for real graph queries (shortest path, multi-hop traversal at scale).

### 4.5 Query engine
- Do NOT dump the whole graph into every LLM call. Instead:
  1. Take the user's question, identify likely relevant entities (keyword + embedding match).
  2. Pull a scoped subgraph: those entities + N hops of neighbors.
  3. Pass that subgraph + original source chunks (for citation) + the question to the local Ollama model.
  4. Return an answer with citations back to source documents/pages/slides/cells.
- The chat/answering model can be the same model used for extraction, or a different one pulled via Ollama (e.g., a smaller, faster model for chat since it only needs to reason over an already-scoped subgraph, not raw documents).
- Support explicit modes in addition to free-text chat:
  - `explain <entity>` — everything connected to one node
  - `path <A> <B>` — how two things connect
  - `query <question>` — scoped subgraph + answer

### 4.6 Update / freshness
- Support incremental re-extraction: only re-process documents that changed (hash each source file).
- Keep the graph diffable so re-running doesn't duplicate nodes.

---

## 5. UI Requirements

Two connected views in one app:

### 5.1 Chat panel
- Standard chat UI: message history, streaming responses.
- Every answer shows **citations** (which document + page/slide/sheet the claim came from), clickable to jump to that source.
- Suggested starter questions surfaced on load (like Graphify's "suggested questions" in its report) — e.g., generated from the graph's most-connected nodes.
- Ability to click an entity mentioned in an answer to jump to it in the graph view.

### 5.2 Graph viewer
- Interactive force-directed graph (nodes = entities, edges = relationships), similar to Graphify's `graph.html`.
- Click a node → side panel shows its details, connections, and source documents.
- Filter by entity type, by cluster/community, by confidence (`EXTRACTED` vs `INFERRED`).
- Search box to jump to a node by name.
- Color-coded by community/cluster.
- A way to highlight the subgraph that was used to answer the current chat question (so the user can see *why* the AI answered that way).

### 5.3 Upload / manage panel
- Drag-and-drop upload for any supported file type.
- Status per document: parsed / extracting / done / error.
- "Rebuild graph" / "Update changed documents only" actions.
- List of ingested documents with source metadata.

---

## 6. Suggested tech stack

- **Backend**: Python (FastAPI) — good ecosystem for document parsing (pdfplumber/PyMuPDF, python-pptx, openpyxl, python-docx) and LLM orchestration.
- **LLM**: local models served by **Ollama** (`OLLAMA_BASE_URL`, default `http://localhost:11434`), using `format: "json"` for structured extraction calls. No cloud API keys required or supported.
- **Graph storage**: start with `graph.json`; upgrade to Neo4j if the corpus grows large.
- **Frontend**: React + a graph visualization library (e.g., `react-force-graph`, `d3`, or `vis-network`) for the graph view, plus a simple chat component.
- **Community detection**: `python-igraph` or `networkx` with the Leiden algorithm.

---

## 7. Suggested build order (milestones)

1. **Parsers**: get PDF/PPTX/XLSX/DOCX → normalized chunks working end-to-end, no AI yet.
2. **Extraction**: LLM call per chunk → entities/relationships as JSON, validated against the taxonomy.
3. **Graph builder**: merge into a single `graph.json`, with basic entity resolution and community detection.
4. **CLI query**: `query`, `explain`, `path` commands working against `graph.json` (prove the retrieval logic works before building UI).
5. **Backend API**: wrap ingestion + query in a FastAPI service.
6. **Chat UI**: basic chat that calls the query API and shows citations.
7. **Graph viewer**: interactive visualization wired to the same graph.json, with node click → chat context linking.
8. **Incremental updates**: hash-based re-extraction of changed files only.

---

## 8. Open questions to resolve before building
- Expected document volume (dozens vs. thousands) — affects whether `graph.json` is sufficient or a real graph DB is needed from day one, and matters more here since local extraction throughput is limited by your hardware.
- Single-user tool or does it need multi-user access/auth?
- Where does it run — local tool, internal web app, or hosted product? (Note: "hosted" still means the Ollama instance runs on infrastructure you control, not a third-party API.)
- What GPU/hardware is actually available — this determines which local model is realistic and how long a full extraction pass over the corpus will take.
- Is chat/answer latency acceptable with a local model, or does the query engine need a smaller/faster model than the one used for extraction?
