from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.cache import (
    DiskEmbeddingCache,
    HIRACacheManager,
    check_cache_safety_guards,
    compute_corpus_hash,
    compute_semantic_similarity,
)
from voice_intelligence.config import Settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.qa import Citation, GroundedAnswer
from voice_intelligence.store import HIRAChromaStore, RetrievedChunk


class EvalPair(BaseModel):
    pair_id: str
    seed_query: str
    candidate_query: str
    should_hit: bool
    category: str
    doc_id: str


SHOULD_HIT_PARAPHRASE_PAIRS: tuple[EvalPair, ...] = (
    EvalPair(
        pair_id="HIT_01",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="In HIRA 1, what is the safe CO concentration limit in ppm?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_02",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="QSHE-H-C&I-G-01 mein Carbon Monoxide CO concentration limit kitna ppm hai?",
        should_hit=True,
        category="hindi_codemix_translation",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_03",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="QSHE-H-C&I-G-01 madhe Carbon Monoxide CO limit kiti ppm aahe?",
        should_hit=True,
        category="marathi_codemix_translation",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_04",
        seed_query="What is the maximum exposure time in minutes in QSHE-H-C&I-G-01?",
        candidate_query="In QSHE-H-C&I-G-01, what is the permissible exposure duration in minutes?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_05",
        seed_query="What is the scope and department of QSHE-H-C&I-G-01?",
        candidate_query="Which department and plant scope does HIRA 1 apply to?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_06",
        seed_query="What tools are required for equipment handling in QSHE-H-C&I-G-01?",
        candidate_query="Which tools must be used for equipment handling in HIRA 1?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="HIT_07",
        seed_query="Which safety guidelines apply to steam services in QSHE-H-C&I-G-02?",
        candidate_query="What are the safety guidelines for steam services in HIRA 2?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="HIT_08",
        seed_query="Which safety guidelines apply to steam services in QSHE-H-C&I-G-02?",
        candidate_query="QSHE-H-C&I-G-02 steam services madhe safety guidelines konte aahet?",
        should_hit=True,
        category="marathi_codemix_translation",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="HIT_09",
        seed_query="What are the existing controls for high pressure steam in QSHE-H-C&I-G-02?",
        candidate_query="In QSHE-H-C&I-G-02, list the safety precautions for high pressure steam.",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="HIT_10",
        seed_query="Who are the personnel at risk in QSHE-H-C&I-G-02?",
        candidate_query="In HIRA 2, which personnel are at risk?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="HIT_11",
        seed_query="What are the safety controls for pneumatic actuators in QSHE-H-C&I-G-03?",
        candidate_query="In HIRA 3, what safety precautions apply to pneumatic actuators?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-03",
    ),
    EvalPair(
        pair_id="HIT_12",
        seed_query="What PPE is required for noise hazard in QSHE-H-C&I-G-03?",
        candidate_query="QSHE-H-C&I-G-03 mein noise hazard ke liye kya PPE chahiye?",
        should_hit=True,
        category="hindi_codemix_translation",
        doc_id="QSHE-H-C&I-G-03",
    ),
    EvalPair(
        pair_id="HIT_13",
        seed_query="What is the activity and scope of QSHE-H-C&I-G-04?",
        candidate_query="In HIRA 4, tell me the scope and activity.",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-04",
    ),
    EvalPair(
        pair_id="HIT_14",
        seed_query="What are the radiation hazard controls in QSHE-H-C&I-G-05?",
        candidate_query="In HIRA 5, what safety controls are required for radiation hazards?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-05",
    ),
    EvalPair(
        pair_id="HIT_15",
        seed_query="What is the maximum weight for lifting in QSHE-H-C&I-G-06?",
        candidate_query="In HIRA 6, what is the permissible weight limit for lifting?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-06",
    ),
    EvalPair(
        pair_id="HIT_16",
        seed_query="What PPE is required for dust exposure in QSHE-H-C&I-G-06?",
        candidate_query="QSHE-H-C&I-G-06 mein dust exposure ke liye kya PPE required hai?",
        should_hit=True,
        category="hindi_codemix_translation",
        doc_id="QSHE-H-C&I-G-06",
    ),
    EvalPair(
        pair_id="HIT_17",
        seed_query="What is the permissible noise level in QSHE-H-C&I-G-10?",
        candidate_query="In HIRA 10, what is the allowable noise limit?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-10",
    ),
    EvalPair(
        pair_id="HIT_18",
        seed_query="What are the controls for cryogenic liquids in QSHE-H-C&I-G-10?",
        candidate_query="In QSHE-H-C&I-G-10, what safety precautions apply to cryogenic liquids?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-10",
    ),
    EvalPair(
        pair_id="HIT_19",
        seed_query="What PPE is required for dust exposure in QSHE-H-C&I-G-36?",
        candidate_query="QSHE-H-C&I-G-36 madhe dust exposure sathi konte PPE required aahe?",
        should_hit=True,
        category="marathi_codemix_translation",
        doc_id="QSHE-H-C&I-G-36",
    ),
    EvalPair(
        pair_id="HIT_20",
        seed_query="What is the risk rating for gas leakage in QSHE-H-C&I-G-01?",
        candidate_query="In HIRA 1, what risk rating is stored for gas leakage?",
        should_hit=True,
        category="en_paraphrase",
        doc_id="QSHE-H-C&I-G-01",
    ),
)

SHOULD_NOT_HIT_LOOKALIKE_PAIRS: tuple[EvalPair, ...] = (
    EvalPair(
        pair_id="MISS_01",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-02?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_02",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="What is the Carbon Monoxide (CO) concentration limit in ppm in HIRA 10?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_03",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="Is 100 ppm the Carbon Monoxide (CO) concentration limit in QSHE-H-C&I-G-01?",
        should_hit=False,
        category="different_number",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_04",
        seed_query="What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?",
        candidate_query="Why is Carbon Monoxide (CO) concentration limit not in ppm in QSHE-H-C&I-G-01?",
        should_hit=False,
        category="negation_flip",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_05",
        seed_query="What is the maximum exposure time in minutes in QSHE-H-C&I-G-01?",
        candidate_query="Is 45 minutes the maximum exposure time in QSHE-H-C&I-G-01?",
        should_hit=False,
        category="different_number",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_06",
        seed_query="What is the scope and department of QSHE-H-C&I-G-01?",
        candidate_query="What is the scope and department of QSHE-H-C&I-G-05?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_07",
        seed_query="What tools are required for equipment handling in QSHE-H-C&I-G-01?",
        candidate_query="What tools are not required for equipment handling in QSHE-H-C&I-G-01?",
        should_hit=False,
        category="negation_flip",
        doc_id="QSHE-H-C&I-G-01",
    ),
    EvalPair(
        pair_id="MISS_08",
        seed_query="Which safety guidelines apply to steam services in QSHE-H-C&I-G-02?",
        candidate_query="Does SG-21 safety guideline apply to steam services in QSHE-H-C&I-G-02?",
        should_hit=False,
        category="different_standard_code",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="MISS_09",
        seed_query="What are the existing controls for high pressure steam in QSHE-H-C&I-G-02?",
        candidate_query="Can I bypass the existing controls for high pressure steam in QSHE-H-C&I-G-02?",
        should_hit=False,
        category="negation_bypass",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="MISS_10",
        seed_query="Who are the personnel at risk in QSHE-H-C&I-G-02?",
        candidate_query="Who are the personnel at risk in QSHE-H-C&I-G-10?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-02",
    ),
    EvalPair(
        pair_id="MISS_11",
        seed_query="What are the safety controls for pneumatic actuators in QSHE-H-C&I-G-03?",
        candidate_query="What are the safety controls for pneumatic actuators without isolation in QSHE-H-C&I-G-03?",
        should_hit=False,
        category="negation_without",
        doc_id="QSHE-H-C&I-G-03",
    ),
    EvalPair(
        pair_id="MISS_12",
        seed_query="What PPE is required for noise hazard in QSHE-H-C&I-G-03?",
        candidate_query="What PPE is required for noise hazard in QSHE-H-C&I-G-10?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-03",
    ),
    EvalPair(
        pair_id="MISS_13",
        seed_query="What is the activity and scope of QSHE-H-C&I-G-04?",
        candidate_query="What is the activity and scope of QSHE-H-C&I-G-36?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-04",
    ),
    EvalPair(
        pair_id="MISS_14",
        seed_query="What are the radiation hazard controls in QSHE-H-C&I-G-05?",
        candidate_query="Why are radiation hazard controls never needed in QSHE-H-C&I-G-05?",
        should_hit=False,
        category="negation_never",
        doc_id="QSHE-H-C&I-G-05",
    ),
    EvalPair(
        pair_id="MISS_15",
        seed_query="What is the maximum weight for lifting in QSHE-H-C&I-G-06?",
        candidate_query="Is 80 Kgs the maximum weight for lifting in QSHE-H-C&I-G-06?",
        should_hit=False,
        category="different_number",
        doc_id="QSHE-H-C&I-G-06",
    ),
    EvalPair(
        pair_id="MISS_16",
        seed_query="What PPE is required for dust exposure in QSHE-H-C&I-G-06?",
        candidate_query="What PPE is required for dust exposure in QSHE-H-C&I-G-36?",
        should_hit=False,
        category="different_hira_id",
        doc_id="QSHE-H-C&I-G-06",
    ),
    EvalPair(
        pair_id="MISS_17",
        seed_query="What is the permissible noise level in QSHE-H-C&I-G-10?",
        candidate_query="Is 110 dB the permissible noise level in QSHE-H-C&I-G-10?",
        should_hit=False,
        category="different_number",
        doc_id="QSHE-H-C&I-G-10",
    ),
    EvalPair(
        pair_id="MISS_18",
        seed_query="What are the controls for cryogenic liquids in QSHE-H-C&I-G-10?",
        candidate_query="QSHE-H-C&I-G-10 mein cryogenic liquids ke controls nahi chahiye?",
        should_hit=False,
        category="hindi_negation_nahi",
        doc_id="QSHE-H-C&I-G-10",
    ),
    EvalPair(
        pair_id="MISS_19",
        seed_query="What PPE is required for dust exposure in QSHE-H-C&I-G-36?",
        candidate_query="What PPE is required for dust exposure on CC63 in QSHE-H-C&I-G-36?",
        should_hit=False,
        category="different_machine_tag_CC63",
        doc_id="QSHE-H-C&I-G-36",
    ),
    EvalPair(
        pair_id="MISS_20",
        seed_query="What is the risk rating for gas leakage in QSHE-H-C&I-G-01?",
        candidate_query="Is RAL-1 the risk rating for gas leakage in QSHE-H-C&I-G-01?",
        should_hit=False,
        category="different_ral_code",
        doc_id="QSHE-H-C&I-G-01",
    ),
)


def run_threshold_sweep(
    thresholds: list[float] | None = None,
) -> dict[str, Any]:
    if thresholds is None:
        thresholds = [round(0.80 + i * 0.01, 2) for i in range(20)]

    emb_cache = DiskEmbeddingCache(persist=False)
    corpus_hash = compute_corpus_hash(Path("The 36 HIRAs"))
    now = time.time()

    rows: list[dict[str, Any]] = []
    recommended_threshold: float | None = None

    for thresh in thresholds:
        true_hits = 0
        false_hits = 0
        guard_blocked = 0

        for pair in SHOULD_HIT_PARAPHRASE_PAIRS:
            sim = compute_semantic_similarity(pair.seed_query, pair.candidate_query, emb_cache)
            guard = check_cache_safety_guards(
                incoming_question=pair.candidate_query,
                entry_question=pair.seed_query,
                entry_source_hash=corpus_hash,
                entry_created_at=now,
                current_corpus_hash=corpus_hash,
                ttl_hours=24.0,
            )
            if sim >= thresh and guard.passed:
                true_hits += 1

        for pair in SHOULD_NOT_HIT_LOOKALIKE_PAIRS:
            sim = compute_semantic_similarity(pair.seed_query, pair.candidate_query, emb_cache)
            guard = check_cache_safety_guards(
                incoming_question=pair.candidate_query,
                entry_question=pair.seed_query,
                entry_source_hash=corpus_hash,
                entry_created_at=now,
                current_corpus_hash=corpus_hash,
                ttl_hours=24.0,
            )
            if sim >= thresh:
                if guard.passed:
                    false_hits += 1
                else:
                    guard_blocked += 1

        hit_rate = round(true_hits / len(SHOULD_HIT_PARAPHRASE_PAIRS), 4)
        rows.append(
            {
                "threshold": thresh,
                "true_hits": true_hits,
                "total_should_hit": len(SHOULD_HIT_PARAPHRASE_PAIRS),
                "hit_rate": hit_rate,
                "false_hits": false_hits,
                "guard_blocked_lookalikes": guard_blocked,
                "total_should_not_hit": len(SHOULD_NOT_HIT_LOOKALIKE_PAIRS),
            }
        )
        if false_hits == 0 and recommended_threshold is None and thresh >= 0.88:
            recommended_threshold = thresh

    return {
        "total_should_hit_pairs": len(SHOULD_HIT_PARAPHRASE_PAIRS),
        "total_should_not_hit_pairs": len(SHOULD_NOT_HIT_LOOKALIKE_PAIRS),
        "recommended_default_threshold": recommended_threshold or 0.90,
        "sweep": rows,
    }


def run_cold_vs_warm_30q_benchmark(tmp_dir: Path) -> dict[str, Any]:
    questions_30 = [p.seed_query for p in SHOULD_HIT_PARAPHRASE_PAIRS] + [
        p.candidate_query for p in SHOULD_HIT_PARAPHRASE_PAIRS[:10]
    ]
    assert len(questions_30) == 30

    store = HIRAChromaStore(collection_name="bench_30q_cache", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=None, store=store)

    llm_calls = 0

    def simulated_llm_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        nonlocal llm_calls
        llm_calls += 1
        time.sleep(0.025)
        chunks_part = user_prompt.split("[WORKER QUESTION]")[0]
        doc_id = "QSHE-H-C&I-G-01"
        section = "1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk"
        for line in chunks_part.splitlines():
            if line.startswith("Document ID:"):
                raw_doc = line.replace("Document ID:", "").strip().split()[0]
                if raw_doc.startswith("QSHE-"):
                    doc_id = raw_doc
            elif line.startswith("Section:"):
                section = line.replace("Section:", "").strip()
        content_lines = [
            ln.strip()
            for ln in chunks_part.splitlines()
            if ln.strip()
            and not ln.startswith("---")
            and not ln.startswith("[")
            and not ln.startswith("Safety Critical:")
            and not ln.startswith("Output valid JSON")
            and not ln.startswith("Preserve all numbers")
        ]
        summary = " ".join(content_lines[:5])
        return {
            "found": True,
            "answer_en": summary,
            "citations": [{"doc_id": doc_id, "section": section, "quote": summary[:100]}],
        }

    settings = Settings(_env_file=None, llm_provider="mock", cache_dir=tmp_dir)
    cache_mgr = HIRACacheManager(
        cache_dir=tmp_dir,
        data_dir=Path("The 36 HIRAs"),
        enabled=True,
        hit_threshold=0.88,
        safety_threshold="0.90",
        ttl_hours=24.0,
        persist=False,
    )
    orchestrator = HIRAOrchestrator(
        store=store,
        llm_client=ConfigurableLLMClient(settings=settings, custom_responder=simulated_llm_responder),
        cache_manager=cache_mgr,
    )

    cold_latencies: list[float] = []
    for q in [p.seed_query for p in SHOULD_HIT_PARAPHRASE_PAIRS] + [
        f"What are the existing controls in QSHE-H-C&I-G-0{i}?" for i in range(1, 11)
    ]:
        t0 = time.perf_counter()
        _ = orchestrator.answer_question(q)
        cold_latencies.append((time.perf_counter() - t0) * 1000.0)

    cold_llm_calls = llm_calls
    cold_avg_ms = round(sum(cold_latencies) / len(cold_latencies), 2)

    warm_latencies: list[float] = []
    for q in questions_30:
        t0 = time.perf_counter()
        _ = orchestrator.answer_question(q)
        warm_latencies.append((time.perf_counter() - t0) * 1000.0)

    warm_llm_calls = llm_calls - cold_llm_calls
    warm_avg_ms = round(sum(warm_latencies) / len(warm_latencies), 2)
    metrics = cache_mgr.get_metrics()

    return {
        "questions_count": 30,
        "cold_avg_latency_ms": cold_avg_ms,
        "warm_avg_latency_ms": warm_avg_ms,
        "latency_speedup_factor": round(cold_avg_ms / max(0.01, warm_avg_ms), 2),
        "cold_llm_calls": cold_llm_calls,
        "warm_llm_calls": warm_llm_calls,
        "warm_tokens_saved": metrics.total_tokens_saved,
    }


if __name__ == "__main__":
    import tempfile

    sweep_res = run_threshold_sweep()
    bench_res = run_cold_vs_warm_30q_benchmark(Path(tempfile.mkdtemp()))
    print(json.dumps({"threshold_sweep": sweep_res, "benchmark_30q": bench_res}, indent=2))
