"""bizgraph CLI. Every command is a thin wrapper around the same
bizgraph.* functions the FastAPI routes call — no pipeline logic lives
here directly.
"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from bizgraph import config
from bizgraph.ingestion import manifest as manifest_mod

app = typer.Typer(add_completion=False, help="Local business knowledge graph assistant.")
console = Console()

SUPPORTED_SUFFIXES = set(manifest_mod.DOC_TYPE_BY_EXT.keys())


@app.command()
def ingest(path: Path = typer.Argument(..., help="File or directory to ingest.")) -> None:
    """Parse one file (or every supported file in a directory) into chunks."""
    if path.is_dir():
        files = sorted(p for p in path.rglob("*") if p.suffix.lower() in SUPPORTED_SUFFIXES)
    elif path.is_file():
        files = [path]
    else:
        console.print(f"[red]No such file or directory: {path}[/red]")
        raise typer.Exit(1)

    if not files:
        console.print("[yellow]No supported files found.[/yellow]")
        raise typer.Exit(0)

    for f in files:
        try:
            record = manifest_mod.ingest_file(f)
        except manifest_mod.UnsupportedFileType as exc:
            console.print(f"[yellow]Skipping {f.name}: {exc}[/yellow]")
            continue
        if record.status == "error":
            console.print(f"[red]{f.name}: FAILED — {record.error}[/red]")
        else:
            console.print(
                f"[green]{f.name}[/green]: doc_id={record.doc_id} "
                f"chunks={record.chunk_count} -> data/chunks/{record.doc_id}.json"
            )


@app.command()
def status() -> None:
    """Show the document manifest as a table."""
    documents = manifest_mod.load_manifest()
    table = Table(title="Documents")
    for col in ("filename", "doc_id", "type", "status", "chunks", "stale"):
        table.add_column(col)
    for rec in documents.values():
        table.add_row(
            rec.filename,
            rec.doc_id[:8],
            rec.doc_type,
            rec.status,
            str(rec.chunk_count),
            "yes" if rec.is_stale else "no",
        )
    console.print(table)


@app.command()
def extract(
    doc_id: str = typer.Option(None, "--doc-id", help="Extract a single document by ID."),
    all_docs: bool = typer.Option(False, "--all", help="Extract every ingested document."),
    model: str = typer.Option(None, "--model", help="Override the Ollama model to use."),
) -> None:
    """Run entity/relationship extraction over parsed chunks via Ollama."""
    from bizgraph.extraction.extractor import extract_all

    if not doc_id and not all_docs:
        console.print("[red]Pass --doc-id <id> or --all[/red]")
        raise typer.Exit(1)

    documents = manifest_mod.load_manifest()
    ids = [doc_id] if doc_id else list(documents.keys())
    console.print(f"Extracting {len(ids)} document(s) with model={model or config.OLLAMA_EXTRACT_MODEL}...")
    results = extract_all(ids, model=model)
    for r in results:
        name = documents.get(r["doc_id"])
        filename = name.filename if name else r["doc_id"]
        n_entities = sum(len(c["entities"]) for c in r["chunks"])
        n_rels = sum(len(c["relationships"]) for c in r["chunks"])
        status = "[red]FAILED CHUNKS[/red]" if r["failed_chunk_ids"] else "[green]ok[/green]"
        console.print(
            f"{filename}: entities={n_entities} relationships={n_rels} "
            f"failed_chunks={len(r['failed_chunk_ids'])} {status}"
        )


@app.command()
def build(
    no_llm_tiebreak: bool = typer.Option(False, "--no-llm-tiebreak", help="Skip LLM tiebreaker for ambiguous entity merges."),
    no_llm_labels: bool = typer.Option(False, "--no-llm-labels", help="Skip LLM community labeling (use fallback labels)."),
) -> None:
    """Merge all extractions into graph.json (entity resolution + community detection)."""
    from bizgraph.graph.builder import build_graph

    graph = build_graph(use_llm_tiebreaker=not no_llm_tiebreak, label_with_llm=not no_llm_labels)
    console.print(
        f"[green]graph.json built[/green]: {graph.stats.node_count} nodes, "
        f"{graph.stats.edge_count} edges, {len(graph.communities)} communities"
    )


@app.command()
def rebuild(model: str = typer.Option(None, "--model")) -> None:
    """Full pipeline over ALL ingested documents: re-ingest, re-extract, rebuild graph."""
    from bizgraph.extraction.extractor import extract_all
    from bizgraph.graph.builder import build_graph

    documents = manifest_mod.load_manifest()
    for rec in list(documents.values()):
        source = config.UPLOADS_DIR / rec.doc_id / rec.filename
        manifest_mod.ingest_file(source, original_filename=rec.filename)
    console.print(f"Re-ingested {len(documents)} document(s).")

    ids = list(manifest_mod.load_manifest().keys())
    extract_all(ids, model=model)
    console.print("Extraction complete.")

    graph = build_graph()
    console.print(
        f"[green]graph.json rebuilt[/green]: {graph.stats.node_count} nodes, {graph.stats.edge_count} edges"
    )


@app.command()
def update(model: str = typer.Option(None, "--model")) -> None:
    """Incremental: re-ingest/re-extract only documents whose content hash changed, then rebuild graph.json."""
    from bizgraph.extraction.extractor import extract_all
    from bizgraph.graph.builder import build_graph

    documents = manifest_mod.load_manifest()
    for doc_id in list(documents.keys()):
        manifest_mod.refresh_hash(doc_id)

    stale_ids = manifest_mod.stale_doc_ids()
    if not stale_ids:
        console.print("[yellow]No stale documents — nothing to re-ingest/re-extract.[/yellow]")
    else:
        console.print(f"Re-ingesting + re-extracting {len(stale_ids)} stale document(s)...")
        documents = manifest_mod.load_manifest()
        for doc_id in stale_ids:
            rec = documents[doc_id]
            source = config.UPLOADS_DIR / doc_id / rec.filename
            manifest_mod.ingest_file(source, original_filename=rec.filename)
        extract_all(stale_ids, model=model)

    graph = build_graph()
    console.print(
        f"[green]graph.json updated[/green]: {graph.stats.node_count} nodes, {graph.stats.edge_count} edges "
        f"({len(stale_ids)} doc(s) re-processed)"
    )


def _run_streaming(agen) -> None:
    import asyncio

    async def _consume():
        final = None
        async for event in agen:
            if event["type"] == "token":
                console.print(event["content"], end="")
            elif event["type"] == "done":
                final = event
        console.print()
        return final

    final = asyncio.run(_consume())
    if not final:
        return
    if final.get("path") is not None:
        console.print(f"\n[dim]Path: {' -> '.join(final['path'])}[/dim]")
    elif "path" in final and final["path"] is None:
        return
    citations = final.get("citations") or []
    if citations:
        console.print("\n[bold]Sources:[/bold]")
        for c in citations:
            loc = ", ".join(f"{k}={v}" for k, v in c["location"].items()) if c["location"] else ""
            console.print(f"  [{c['index']}] {c['filename']} {loc}")
    if final.get("truncated"):
        console.print("[yellow]Note: subgraph was truncated to fit the context window.[/yellow]")


@app.command()
def query(question: str, model: str = typer.Option(None, "--model")) -> None:
    """Ask a free-text question, answered from a scoped subgraph with citations."""
    from bizgraph.query.engine import query as query_engine

    _run_streaming(query_engine(question, model=model))


@app.command()
def explain(entity: str, model: str = typer.Option(None, "--model")) -> None:
    """Show everything connected to one entity."""
    from bizgraph.query.engine import explain as explain_engine

    _run_streaming(explain_engine(entity, model=model))


@app.command()
def path(source: str, target: str, model: str = typer.Option(None, "--model")) -> None:
    """Show how two entities connect."""
    from bizgraph.query.engine import path as path_engine

    _run_streaming(path_engine(source, target, model=model))


@app.command()
def serve(
    host: str = typer.Option(config.API_HOST, "--host"),
    port: int = typer.Option(config.API_PORT, "--port"),
    reload: bool = typer.Option(False, "--reload"),
) -> None:
    """Run the FastAPI backend."""
    import uvicorn

    uvicorn.run("bizgraph.api.app:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
