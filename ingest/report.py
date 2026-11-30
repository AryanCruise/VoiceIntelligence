"""Checkpoint / operational reports for HIRA ingest runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .compile import CompiledGraph
from .prepare import PrepareResult


def _first_node(graph: CompiledGraph, label: str) -> dict[str, Any] | None:
    for n in graph.nodes:
        if label in n.get("labels", []):
            return n
    return None


def _first_edge(graph: CompiledGraph, rel_type: str) -> dict[str, Any] | None:
    for e in graph.edges:
        if e.get("type") == rel_type:
            return e
    return None


def _node_snippet(n: dict[str, Any] | None) -> dict[str, Any] | None:
    if not n:
        return None
    return {
        "id": n.get("id"),
        "labels": n.get("labels"),
        "card": n.get("card"),
        "anchor_text": n.get("anchor_text"),
        "embed_hash": n.get("embed_hash"),
        "embedding_dim": len(n["embedding"]) if n.get("embedding") else None,
    }


def _edge_snippet(e: dict[str, Any] | None) -> dict[str, Any] | None:
    if not e:
        return None
    return {
        "type": e.get("type"),
        "start_id": e.get("start_id"),
        "end_id": e.get("end_id"),
        "fwd_text": e.get("fwd_text"),
        "rev_text": e.get("rev_text"),
        "props": {
            k: v
            for k, v in e.items()
            if k
            not in (
                "type",
                "start_id",
                "end_id",
                "fwd_text",
                "rev_text",
                "ingest_run",
            )
        },
    }


def counts(graph: CompiledGraph) -> dict[str, int]:
    return {
        "documents": sum(1 for n in graph.nodes if "Document" in n.get("labels", [])),
        "hazards": sum(1 for n in graph.nodes if "Hazard" in n.get("labels", [])),
        "controls": sum(1 for n in graph.nodes if "Control" in n.get("labels", [])),
        "legal": sum(1 for n in graph.nodes if "Legal" in n.get("labels", [])),
        "terms": sum(1 for n in graph.nodes if "Term" in n.get("labels", [])),
        "edges": len(graph.edges),
        "conflicts": len(graph.conflicts),
    }


def report_checkpoint(
    graph: CompiledGraph,
    prepared: PrepareResult,
    *,
    verify: dict[str, Any] | None = None,
    load: dict[str, Any] | None = None,
    paths: dict[str, Path] | None = None,
    manifest: Path | None = None,
    timings: dict[str, float] | None = None,
    pytest_summary: dict[str, Any] | None = None,
    meta: dict[str, Any] | None = None,
    indexes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Full HIRA-1 checkpoint payload for printing and saving."""
    unresolved = [
        {
            "kind": c.kind,
            "doc_id": c.doc_id,
            "message": c.message,
            "details": c.details,
        }
        for c in graph.conflicts
        if c.kind == "unresolved_used_in"
    ]
    conflicts = [
        {
            "kind": c.kind,
            "doc_id": c.doc_id,
            "message": c.message,
            "details": c.details,
        }
        for c in graph.conflicts
    ]

    example_nodes = {
        label: _node_snippet(_first_node(graph, label))
        for label in ("Document", "Hazard", "Control", "Legal", "Term")
    }
    example_edges = {
        rel: _edge_snippet(_first_edge(graph, rel))
        for rel in (
            "HAS_HAZARD",
            "CONTROLLED_BY",
            "CITES",
            "USES_TERM",
            "MENTIONS",
            "NEEDS",
        )
    }

    emb_dims = [
        len(n["embedding"])
        for n in graph.nodes
        if n.get("embedding") is not None
    ]
    report = {
        "docs": [d.doc_id for d in prepared.docs],
        "docs_loaded_count": len(prepared.docs),
        "failed": list(prepared.failed),
        "counts": counts(graph),
        "expected_hira_1_reference": {
            "documents": 1,
            "hazards": 3,
            "controls": 11,
            "legal": 4,
            "terms": 39,
        },
        "embedding": {
            "model": graph.model_name,
            "model_calls": graph.model_calls,
            "nodes_with_vectors": len(emb_dims),
            "dims_ok": all(d == 1536 for d in emb_dims) if emb_dims else False,
            "sample_dim": emb_dims[0] if emb_dims else None,
        },
        "example_nodes": example_nodes,
        "example_edges": example_edges,
        "conflicts": conflicts,
        "unresolved_references": unresolved,
        "warnings": graph.warnings,
        "infos": graph.infos,
        "timings": timings or {},
        "load": load,
        "verify": verify,
        "pytest": pytest_summary,
        "meta": meta,
        "indexes": indexes,
        "paths": {k: str(v) for k, v in (paths or {}).items()},
        "manifest": str(manifest) if manifest else None,
    }
    return report


def write_checkpoint(report: dict[str, Any], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    return path


def format_checkpoint_text(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("=== HIRA 1 ingest checkpoint ===")
    lines.append(f"docs: {report.get('docs')}")
    lines.append(f"counts: {json.dumps(report.get('counts'))}")
    lines.append(f"docs_loaded: {report.get('docs_loaded_count')}")
    lines.append(f"failed: {json.dumps(report.get('failed') or [])}")
    if report.get("expected_hira_1_reference"):
        lines.append(
            f"hira_1_reference: {json.dumps(report.get('expected_hira_1_reference'))}"
        )
    emb = report.get("embedding") or {}
    lines.append(
        f"embedding: model={emb.get('model')} calls={emb.get('model_calls')} "
        f"vectors={emb.get('nodes_with_vectors')} dims_ok={emb.get('dims_ok')}"
    )
    lines.append("")
    lines.append("--- example nodes (card / anchor_text) ---")
    for label, snip in (report.get("example_nodes") or {}).items():
        if not snip:
            lines.append(f"{label}: (missing)")
            continue
        lines.append(f"[{label}] id={snip.get('id')}")
        lines.append(f"  card: {snip.get('card')}")
        at = snip.get("anchor_text") or ""
        lines.append(f"  anchor_text: {at[:400]}{'…' if len(at) > 400 else ''}")
        lines.append(f"  embedding_dim: {snip.get('embedding_dim')}")
    lines.append("")
    lines.append("--- example edges (fwd / rev) ---")
    for rel, snip in (report.get("example_edges") or {}).items():
        if not snip:
            lines.append(f"{rel}: (missing)")
            continue
        lines.append(
            f"[{rel}] {snip.get('start_id')} -> {snip.get('end_id')}"
        )
        lines.append(f"  fwd: {snip.get('fwd_text')}")
        lines.append(f"  rev: {snip.get('rev_text')}")
    lines.append("")
    conflicts = report.get("conflicts") or []
    lines.append(f"conflicts ({len(conflicts)}):")
    if not conflicts:
        lines.append("  (none)")
    else:
        for c in conflicts[:30]:
            lines.append(f"  - {c.get('kind')}: {c.get('message')}")
    unresolved = report.get("unresolved_references") or []
    lines.append(f"unresolved_references ({len(unresolved)}):")
    if not unresolved:
        lines.append("  (none)")
    else:
        for u in unresolved:
            lines.append(f"  - {u.get('message')}")
    verify = report.get("verify") or {}
    lines.append("")
    lines.append(f"verify.passed: {verify.get('passed')}")
    for chk in verify.get("checks") or []:
        mark = "PASS" if chk.get("passed") else "FAIL"
        lines.append(f"  [{mark}] {chk.get('check')}: {chk.get('detail')}")
    if report.get("pytest"):
        lines.append(f"pytest: {json.dumps(report['pytest'])}")
    if report.get("meta"):
        lines.append(f"meta: {json.dumps(report['meta'], default=str)}")
    if report.get("indexes"):
        lines.append("indexes:")
        for idx in report["indexes"]:
            lines.append(
                f"  - {idx.get('name')}: label={idx.get('label')} "
                f"property={idx.get('property')} dim={idx.get('dimension')} "
                f"sim={idx.get('similarity')} state={idx.get('state')} "
                f"pop={idx.get('populationPercent')}"
            )
    lines.append(f"manifest: {report.get('manifest')}")
    lines.append(f"timings: {json.dumps(report.get('timings') or {})}")
    return "\n".join(lines) + "\n"
