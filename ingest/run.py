"""CLI and orchestration for HIRA → Neo4j ingest.

Commands: init, compile, embed, load, verify, run, stats
Scope is controlled by ingest/config.yaml (default: HIRA 1 only).
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

from . import __version__
from . import db as neo
from .ai import FAKE_MODEL, OpenRouterClient
from .compile import compile_graph, write_compiled, write_run_manifest
from .config import (
    Settings,
    assert_neo4j_settings,
    assert_openrouter_key,
    load_settings,
    openrouter_key_status,
)
from .prepare import prepare
from .report import format_checkpoint_text, report_checkpoint, write_checkpoint

app = typer.Typer(
    name="ingest",
    help="HIRA graph ingest (OpenRouter embeddings → Neo4j).",
    add_completion=False,
)
log = logging.getLogger("ingest")


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _settings(config: Optional[Path]) -> Settings:
    return load_settings(config)


def _resolve_hira_ids(
    settings: Settings,
    hira: Optional[int],
    all_flag: bool,
) -> list[int]:
    if all_flag:
        return list(settings.hira_ids)
    if hira is not None:
        settings.assert_hira_allowed(hira)
        return [hira]
    return list(settings.hira_ids)


def _print_banner(settings: Settings) -> None:
    key_status = openrouter_key_status(settings.openrouter_api_key)
    typer.echo(
        json.dumps(
            {
                "ingest_version": __version__,
                "tmpl_version": settings.tmpl_version,
                "schema_version": settings.schema_version,
                "embedding_model": settings.embedding_model,
                "embedding_dim": settings.embedding_dim,
                "embed_tier": settings.embed_tier,
                "chat_default": settings.chat_default,
                "scope_hira_ids": settings.hira_ids,
                "output_v2": str(settings.output_v2),
                "work_v2": str(settings.work_v2),
                "build_dir": str(settings.build_dir),
                "neo4j_database": settings.neo4j_database,
                "neo4j_uri_set": bool(settings.neo4j_uri),
                "openrouter_key": {
                    "set": key_status["set"],
                    "starts_with_sk_or": key_status["starts_with_sk_or"],
                    "length": key_status["length"],
                    "looks_valid": key_status["looks_valid"],
                },
            },
            indent=2,
        )
    )


def _preflight_embed(settings: Settings) -> None:
    if settings.embed_tier == "fake":
        return
    assert_openrouter_key(settings, required=True)


def _preflight_neo4j(settings: Settings) -> None:
    assert_neo4j_settings(settings)


def _emit_checkpoint(
    settings: Settings,
    graph,
    prepared,
    *,
    run_id: str,
    paths,
    manifest: Path,
    timings: dict,
    load_report=None,
    verify_report=None,
) -> dict:
    report = report_checkpoint(
        graph,
        prepared,
        verify=verify_report,
        load=load_report,
        paths=paths,
        manifest=manifest,
        timings=timings,
        meta=neo.read_meta(settings) if load_report is not None else None,
        indexes=neo.wait_indexes(settings) if load_report is not None else None,
    )
    out = settings.build_dir / "compiled" / f"checkpoint_{run_id}.json"
    write_checkpoint(report, out)
    text_path = settings.build_dir / "compiled" / f"checkpoint_{run_id}.txt"
    text_path.write_text(format_checkpoint_text(report), encoding="utf-8")
    typer.echo(format_checkpoint_text(report))
    typer.echo(f"checkpoint_json: {out}")
    return report


@app.callback()
def main(
    ctx: typer.Context,
    config: Optional[Path] = typer.Option(
        None, "--config", help="Path to ingest/config.yaml"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    _setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["settings"] = _settings(config)
    ctx.obj["config_path"] = config


@app.command("init")
def cmd_init(
    ctx: typer.Context,
    rebuild: bool = typer.Option(False, "--rebuild"),
) -> None:
    """Create Neo4j constraints, indexes, and Meta node."""
    settings: Settings = ctx.obj["settings"]
    _print_banner(settings)
    _preflight_neo4j(settings)
    model = FAKE_MODEL if settings.embed_tier == "fake" else settings.embedding_model
    report = neo.init_schema(settings, model_name=model, rebuild=rebuild)
    typer.echo(json.dumps(report, indent=2, default=str))


@app.command("compile")
def cmd_compile(
    ctx: typer.Context,
    hira: Optional[int] = typer.Option(None, "--hira"),
    all_flag: bool = typer.Option(False, "--all"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    no_embed: bool = typer.Option(
        False, "--no-embed", help="Compile texts only; skip OpenRouter calls"
    ),
) -> None:
    """Prepare + compile (optionally embed) and write build/compiled."""
    settings: Settings = ctx.obj["settings"]
    ids = _resolve_hira_ids(settings, hira, all_flag)
    _print_banner(settings)
    do_embed = not no_embed
    if do_embed:
        _preflight_embed(settings)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    t0 = time.perf_counter()
    prepared = prepare(settings, ids)
    t1 = time.perf_counter()
    client = OpenRouterClient(settings)
    graph = compile_graph(
        settings,
        prepared,
        ingest_run=run_id,
        client=client,
        attach_embeddings=do_embed,
    )
    t2 = time.perf_counter()
    paths = write_compiled(settings, graph)
    manifest = write_run_manifest(
        settings,
        run_id=run_id,
        graph=graph,
        prepared=prepared,
        timings={"prepare_s": t1 - t0, "compile_s": t2 - t1},
        extra={
            "dry_run": dry_run,
            "paths_written": {k: str(v) for k, v in paths.items()},
        },
    )
    _emit_checkpoint(
        settings,
        graph,
        prepared,
        run_id=run_id,
        paths=paths,
        manifest=manifest,
        timings={"prepare_s": t1 - t0, "compile_s": t2 - t1},
    )


@app.command("embed")
def cmd_embed(
    ctx: typer.Context,
    hira: Optional[int] = typer.Option(None, "--hira"),
    all_flag: bool = typer.Option(False, "--all"),
) -> None:
    """Compile with embeddings (cache-aware)."""
    ctx.invoke(cmd_compile, hira=hira, all_flag=all_flag, dry_run=False, no_embed=False)


@app.command("load")
def cmd_load(
    ctx: typer.Context,
    hira: Optional[int] = typer.Option(None, "--hira"),
    all_flag: bool = typer.Option(False, "--all"),
    rebuild: bool = typer.Option(False, "--rebuild"),
) -> None:
    """Compile+embed then load into Neo4j."""
    settings: Settings = ctx.obj["settings"]
    ids = _resolve_hira_ids(settings, hira, all_flag)
    _print_banner(settings)
    _preflight_embed(settings)
    _preflight_neo4j(settings)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prepared = prepare(settings, ids)
    graph = compile_graph(
        settings,
        prepared,
        ingest_run=run_id,
        client=OpenRouterClient(settings),
        attach_embeddings=True,
    )
    paths = write_compiled(settings, graph)
    report = neo.load_graph(settings, graph, rebuild=rebuild)
    manifest = write_run_manifest(
        settings,
        run_id=run_id,
        graph=graph,
        prepared=prepared,
        extra={"load": report},
    )
    _emit_checkpoint(
        settings,
        graph,
        prepared,
        run_id=run_id,
        paths=paths,
        manifest=manifest,
        timings={},
        load_report=report,
    )


@app.command("verify")
def cmd_verify(ctx: typer.Context) -> None:
    """Run Neo4j verification checks."""
    settings: Settings = ctx.obj["settings"]
    _print_banner(settings)
    _preflight_neo4j(settings)
    report = neo.verify(settings)
    typer.echo(json.dumps(report, indent=2, default=str))
    if not report.get("passed"):
        raise typer.Exit(code=1)


@app.command("stats")
def cmd_stats(ctx: typer.Context) -> None:
    """Print graph counts and top terms."""
    settings: Settings = ctx.obj["settings"]
    _preflight_neo4j(settings)
    typer.echo(json.dumps(neo.stats(settings), indent=2, default=str))


@app.command("run")
def cmd_run(
    ctx: typer.Context,
    hira: Optional[int] = typer.Option(None, "--hira"),
    all_flag: bool = typer.Option(False, "--all"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    rebuild: bool = typer.Option(False, "--rebuild"),
) -> None:
    """Full pipeline: init (if needed) → prepare → compile/embed → load → verify."""
    settings: Settings = ctx.obj["settings"]
    ids = _resolve_hira_ids(settings, hira, all_flag)
    _print_banner(settings)
    _preflight_embed(settings)
    if not dry_run:
        _preflight_neo4j(settings)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    timings: dict[str, float] = {}

    t0 = time.perf_counter()
    prepared = prepare(settings, ids)
    timings["prepare_s"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    graph = compile_graph(
        settings,
        prepared,
        ingest_run=run_id,
        client=OpenRouterClient(settings),
        attach_embeddings=True,
    )
    paths = write_compiled(settings, graph)
    timings["compile_s"] = time.perf_counter() - t0

    load_report = None
    verify_report = None
    if not dry_run:
        model = graph.model_name or (
            FAKE_MODEL if settings.embed_tier == "fake" else settings.embedding_model
        )
        t0 = time.perf_counter()
        if neo.read_meta(settings) is None or rebuild:
            neo.init_schema(settings, model_name=model, rebuild=rebuild)
        timings["init_s"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        load_report = neo.load_graph(settings, graph, rebuild=rebuild)
        timings["load_s"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        verify_report = neo.verify(settings, graph)
        timings["verify_s"] = time.perf_counter() - t0

    manifest = write_run_manifest(
        settings,
        run_id=run_id,
        graph=graph,
        prepared=prepared,
        timings=timings,
        extra={
            "dry_run": dry_run,
            "load": load_report,
            "verify": verify_report,
            "failed": prepared.failed,
            "docs_ok": [d.doc_id for d in prepared.docs],
            "written": {k: str(v) for k, v in paths.items()},
        },
    )
    _emit_checkpoint(
        settings,
        graph,
        prepared,
        run_id=run_id,
        paths=paths,
        manifest=manifest,
        timings=timings,
        load_report=load_report,
        verify_report=verify_report,
    )
    if verify_report is not None and not verify_report.get("passed"):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
