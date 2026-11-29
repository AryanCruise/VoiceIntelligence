"""Live-graph integration tests for the high-level answer pack."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_HLR = _ROOT / "high level retrieval"
for _p in (_ROOT, _HLR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from config import HighLevelConfig, RerankConfig  # noqa: E402
from pipeline import HighLevelPipeline  # noqa: E402


def _neo4j_available() -> bool:
    try:
        cfg = HighLevelConfig.from_project()
        from neo4j_client import Neo4jDocumentStore

        store = Neo4jDocumentStore(cfg)
        try:
            store.ensure_doc_index()
            return store.count_documents() > 0
        finally:
            store.close()
    except Exception:
        return False


requires_graph = pytest.mark.skipif(
    not _neo4j_available(), reason="Neo4j graph / doc_embedding not available"
)


@requires_graph
def test_unit_collection_counts_match_graph_for_hira_1():
    cfg = HighLevelConfig.from_project()
    from neo4j_client import Neo4jDocumentStore
    from graph_collect import collect_units_for_docs

    store = Neo4jDocumentStore(cfg)
    try:
        hz = store.fetch_hazards_and_controls(["hira_1"])
        legal = store.fetch_legal(["hira_1"])
        terms = store.fetch_terms(["hira_1"])
        n_ctrl = sum(len(r.get("controls") or []) for r in hz)
        hits = [
            {
                "id": "hira_1",
                "title": hz[0]["doc_title"] if hz else "t",
                "ref": None,
                "organisation": None,
                "department": None,
                "issue_date": None,
                "summary": None,
                "score": 1.0,
            }
        ]
        bundles = collect_units_for_docs(store, hits)
        units = bundles[0].units
        assert sum(1 for u in units if u.type == "hazard") == len(hz)
        assert sum(1 for u in units if u.type == "control") == n_ctrl
        assert sum(1 for u in units if u.type == "legal") == len(legal)
        assert sum(1 for u in units if u.type == "term") == len(terms)
    finally:
        store.close()


@requires_graph
def test_impulse_line_pack_includes_hira_1_hazard_and_control():
    cfg = HighLevelConfig.from_project(
        top_k=5,
        rerank=RerankConfig(provider="openrouter", threshold=0.0),
    )
    # threshold 0.0 keeps all units so we can assert structure; still writes pack
    query = (
        "blocked impulse line on a differential pressure transmitter "
        "poisonous fuel gas instrument maintenance"
    )
    with HighLevelPipeline(cfg) as pipeline:
        result = pipeline.run(query, k=5, threshold=0.15, write_file=True)
        assert result.output_path and result.output_path.exists()
        doc_ids = [r["doc_id"] for r in result.pack["results"]]
        assert "hira_1" in doc_ids
        hira = next(r for r in result.pack["results"] if r["doc_id"] == "hira_1")
        hazards = hira.get("hazards") or []
        assert hazards, "expected at least one hazard/control group for hira_1"
        h1 = next((h for h in hazards if h.get("id") == "hira_1:H1"), hazards[0])
        assert h1.get("situation")
        stored = pipeline.store.get_node_fields(
            "Hazard", h1["id"], ["situation", "harm", "source_ref"]
        )
        assert stored is not None
        assert h1["situation"] == stored["situation"]
        if h1.get("harm") is not None:
            assert h1["harm"] == stored["harm"]


@requires_graph
def test_offtopic_cafeteria_matches_false_or_reports_scores(capsys):
    cfg = HighLevelConfig.from_project(
        top_k=5,
        rerank=RerankConfig(provider="openrouter", threshold=0.55),
    )
    query = "what is on the cafeteria lunch menu today vegetarian specials"
    with HighLevelPipeline(cfg) as pipeline:
        # First inspect raw max scores without threshold filter
        bundles, timings, label = pipeline.score_all_units_for_calibration(query)
        max_score = max(
            (float(u.score or 0.0) for b in bundles for u in b.units),
            default=0.0,
        )
        print(
            f"offtopic max_score={max_score:.4f} reranker={label} "
            f"timings={timings.to_dict()}"
        )
        result = pipeline.run(query, threshold=0.55, write_file=True)

    # At a reasonable threshold, cafeteria should not match HIRA content
    if max_score < 0.55:
        assert result.pack["matches"] is False
    else:
        # Still report — do not lower threshold; just document observation
        print(
            f"NOTE: offtopic query max unit score {max_score:.4f} >= 0.55; "
            f"matches={result.pack['matches']} docs="
            f"{[r['doc_id'] for r in result.pack['results']]}"
        )


@requires_graph
def test_rerank_batch_independence():
    """Scores for the same pairs must agree within 0.01 across batch sizes."""
    cfg = HighLevelConfig.from_project(
        top_k=3,
        rerank=RerankConfig(provider="openrouter", batch_size=32),
    )
    query = "impulse line isolation drain differential pressure transmitter"
    with HighLevelPipeline(cfg) as pipeline:
        hits = pipeline.search_documents(query, k=3)
        from graph_collect import collect_units_for_docs

        bundles = collect_units_for_docs(
            pipeline.store, [h.to_dict() for h in hits]
        )
        units = [u for b in bundles for u in b.units]
        assert len(units) >= 10
        sample = units[:10]
        texts = [u.rerank_text for u in sample]
        reranker = pipeline._get_reranker()

        alone = [reranker.score(query, [t])[0] for t in texts]
        batch10 = reranker.score(query, texts)

        # Batch of 50: pad with other units
        pad = [u.rerank_text for u in units[10:50]]
        while len(pad) + len(texts) < 50 and units:
            pad.append(units[0].rerank_text)
        mixed = texts + pad[: 50 - len(texts)]
        batch50 = reranker.score(query, mixed)[:10]

    print("independence scores (alone / batch10 / batch50):")
    max_diff = 0.0
    for i, (a, b, c) in enumerate(zip(alone, batch10, batch50)):
        d = max(abs(a - b), abs(a - c), abs(b - c))
        max_diff = max(max_diff, d)
        print(f"  [{i}] {a:.4f}  {b:.4f}  {c:.4f}  diff={d:.4f}")

    if max_diff > 0.01:
        # Spec: report and set default batch_size to 1
        print(
            f"INDEPENDENCE FAIL max_diff={max_diff:.4f}; "
            "setting default RerankConfig.batch_size recommendation to 1"
        )
        # Persist recommendation by writing a note file (do not silently ignore)
        note = _ROOT / "build" / "runs" / "rerank_batch_independence_fail.txt"
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(
            f"max_diff={max_diff}\nalone={alone}\nbatch10={batch10}\nbatch50={batch50}\n",
            encoding="utf-8",
        )
        # Update runtime default for subsequent runs in this process
        from config import RerankConfig as RC

        RC.batch_size = 1  # type: ignore[misc]
        pytest.fail(f"rerank batch independence max_diff={max_diff:.4f} > 0.01")
    assert max_diff <= 0.01
