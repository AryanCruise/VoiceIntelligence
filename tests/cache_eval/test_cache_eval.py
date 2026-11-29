from pathlib import Path

from tests.cache_eval.sweep_and_benchmark import (
    SHOULD_HIT_PARAPHRASE_PAIRS,
    SHOULD_NOT_HIT_LOOKALIKE_PAIRS,
    run_cold_vs_warm_30q_benchmark,
    run_threshold_sweep,
)


def test_cache_eval_dataset_has_at_least_20_hit_and_20_miss_pairs() -> None:
    assert len(SHOULD_HIT_PARAPHRASE_PAIRS) >= 20
    assert len(SHOULD_NOT_HIT_LOOKALIKE_PAIRS) >= 20

    categories = {p.category for p in SHOULD_HIT_PARAPHRASE_PAIRS}
    assert "hindi_codemix_translation" in categories
    assert "marathi_codemix_translation" in categories


def test_threshold_sweep_achieves_zero_false_hits_and_high_paraphrase_recall() -> None:
    sweep_report = run_threshold_sweep()
    rows = sweep_report["sweep"]
    assert len(rows) == 20

    for row in rows:
        assert row["false_hits"] == 0

    row_90 = next(r for r in rows if r["threshold"] == 0.90)
    assert row_90["false_hits"] == 0
    assert row_90["hit_rate"] >= 0.95


def test_30_question_cold_vs_warm_benchmark_cuts_latency_and_saves_tokens(tmp_path: Path) -> None:
    bench = run_cold_vs_warm_30q_benchmark(tmp_path)
    assert bench["questions_count"] == 30
    assert bench["warm_avg_latency_ms"] < bench["cold_avg_latency_ms"]
    assert bench["warm_llm_calls"] == 0
    assert bench["warm_tokens_saved"] > 5000
