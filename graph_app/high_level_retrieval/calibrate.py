"""Threshold calibration over starter questions (no auto-write to config).

Call from main.run_calibration(...) or calibrate(path, config=...).
No CLI flags.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .config import HighLevelConfig
from .graph_collect import DocBundle
from .pipeline import HighLevelPipeline


def load_questions(path: Path) -> list[dict[str, Any]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "questions" in data:
        items = data["questions"]
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError(f"Unexpected questions format in {path}")
    out = []
    for item in items:
        q = item.get("question") or item.get("query")
        expected = item.get("expected_doc_ids") or item.get("expected") or []
        if not q:
            continue
        out.append({"question": q, "expected_doc_ids": list(expected)})
    return out


def _best_unit_score(bundle: DocBundle) -> float:
    if not bundle.units:
        return float("-inf")
    return max(float(u.score or 0.0) for u in bundle.units)


def _docs_passing(bundles: list[DocBundle], threshold: float) -> list[str]:
    passed: list[str] = []
    for b in bundles:
        if any(float(u.score or 0.0) >= threshold for u in b.units):
            passed.append(b.doc_id)
    return passed


def _units_passing_count(bundles: list[DocBundle], threshold: float) -> int:
    return sum(
        1
        for b in bundles
        for u in b.units
        if float(u.score or 0.0) >= threshold
    )


def calibrate(
    questions_path: Path,
    config: HighLevelConfig | None = None,
    *,
    grid_steps: int = 15,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    cfg = config or HighLevelConfig.from_project()
    questions = load_questions(questions_path)
    if not questions:
        raise RuntimeError(f"No questions in {questions_path}")

    per_q: list[dict[str, Any]] = []
    all_scores: list[float] = []

    with HighLevelPipeline(cfg) as pipeline:
        for item in questions:
            q = item["question"]
            expected = set(item["expected_doc_ids"])
            bundles, timings, reranker_label = pipeline.score_all_units_for_calibration(
                q, k=cfg.top_k
            )
            scores = [float(u.score or 0.0) for b in bundles for u in b.units]
            all_scores.extend(scores)

            best_expected = float("-inf")
            best_other = float("-inf")
            for b in bundles:
                s = _best_unit_score(b)
                if b.doc_id in expected:
                    best_expected = max(best_expected, s)
                else:
                    best_other = max(best_other, s)
            gap = None
            if best_expected != float("-inf") and best_other != float("-inf"):
                gap = best_expected - best_other
            elif best_expected != float("-inf"):
                gap = None  # no non-expected among retrieved

            per_q.append(
                {
                    "question": q,
                    "expected_doc_ids": sorted(expected),
                    "retrieved_doc_ids": [b.doc_id for b in bundles],
                    "best_expected_score": None
                    if best_expected == float("-inf")
                    else best_expected,
                    "best_other_score": None
                    if best_other == float("-inf")
                    else best_other,
                    "score_gap": gap,
                    "unit_scores_by_doc": {
                        b.doc_id: {
                            u.unit_id: float(u.score or 0.0) for u in b.units
                        }
                        for b in bundles
                    },
                    "timings": timings.to_dict(),
                    "reranker": reranker_label,
                    "_bundles": bundles,  # stripped before save
                }
            )

    if not all_scores:
        raise RuntimeError("No unit scores observed; empty graph or empty retrieval")

    lo, hi = min(all_scores), max(all_scores)
    if hi <= lo:
        candidates = [lo]
    else:
        step = (hi - lo) / max(1, grid_steps - 1)
        candidates = [lo + i * step for i in range(grid_steps)]

    table: list[dict[str, Any]] = []
    for thr in candidates:
        recalls: list[float] = []
        hira_counts: list[int] = []
        unit_counts: list[int] = []
        gaps: list[float] = []
        for row in per_q:
            bundles: list[DocBundle] = row["_bundles"]
            expected = set(row["expected_doc_ids"])
            passing = set(_docs_passing(bundles, thr))
            hit = 1.0 if expected & passing else 0.0
            recalls.append(hit)
            hira_counts.append(len(passing))
            unit_counts.append(_units_passing_count(bundles, thr))
            if row["score_gap"] is not None:
                gaps.append(float(row["score_gap"]))
        table.append(
            {
                "threshold": thr,
                "recall": sum(recalls) / len(recalls) if recalls else 0.0,
                "avg_hiras": sum(hira_counts) / len(hira_counts) if hira_counts else 0.0,
                "avg_units": sum(unit_counts) / len(unit_counts) if unit_counts else 0.0,
                "avg_score_gap": sum(gaps) / len(gaps) if gaps else None,
            }
        )

    # Suggested: highest threshold with recall >= 0.95
    eligible = [r for r in table if r["recall"] >= 0.95]
    note = ""
    if eligible:
        suggested = max(eligible, key=lambda r: r["threshold"])
        suggested_thr = suggested["threshold"]
        note = "Highest threshold keeping recall >= 0.95"
    else:
        best_recall = max(r["recall"] for r in table)
        eligible_best = [r for r in table if r["recall"] == best_recall]
        suggested = max(eligible_best, key=lambda r: r["threshold"])
        suggested_thr = suggested["threshold"]
        note = (
            f"0.95 recall not reached (best recall={best_recall:.3f}); "
            "suggesting highest threshold at best available recall"
        )

    # Strip non-serialisable bundles
    serial_qs = []
    for row in per_q:
        clean = {k: v for k, v in row.items() if k != "_bundles"}
        serial_qs.append(clean)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "questions_path": str(questions_path),
        "score_range": {"min": lo, "max": hi},
        "grid_steps": len(candidates),
        "table": table,
        "suggested_threshold": suggested_thr,
        "suggestion_note": note,
        "per_question": serial_qs,
        "reranker": per_q[0]["reranker"] if per_q else None,
    }

    # Write under graph_app/build/runs (sandbox only)
    out_dir = out_dir or (Path(__file__).resolve().parent.parent / "build" / "runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = out_dir / f"threshold_calibration_{stamp}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["output_path"] = str(out_path)
    return report


def format_calibration_table(report: dict[str, Any]) -> str:
    lines = [
        "=== Threshold calibration ===",
        f"reranker: {report.get('reranker')}",
        f"score range: {report['score_range']['min']:.4f} .. {report['score_range']['max']:.4f}",
        "",
        f"{'threshold':>12}  {'recall':>8}  {'avg_hiras':>10}  {'avg_units':>10}  {'avg_gap':>10}",
    ]
    for row in report["table"]:
        gap = row["avg_score_gap"]
        gap_s = f"{gap:10.4f}" if gap is not None else f"{'n/a':>10}"
        lines.append(
            f"{row['threshold']:12.4f}  {row['recall']:8.3f}  "
            f"{row['avg_hiras']:10.2f}  {row['avg_units']:10.2f}  {gap_s}"
        )
    lines.append("")
    lines.append(f"suggested_threshold: {report['suggested_threshold']:.4f}")
    lines.append(f"note: {report['suggestion_note']}")
    lines.append(f"saved: {report.get('output_path')}")
    return "\n".join(lines)
