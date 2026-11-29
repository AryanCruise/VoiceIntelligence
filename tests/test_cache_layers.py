from pathlib import Path

from voice_intelligence.cache import (
    DiskEmbeddingCache,
    HIRACacheManager,
    check_cache_safety_guards,
    compute_corpus_hash,
    extract_hira_concept_key,
)
from voice_intelligence.qa import NOT_FOUND_MESSAGE, Citation, GroundedAnswer
from voice_intelligence.store import RetrievedChunk


def _sample_verified_answer(question: str, doc_id: str = "QSHE-H-C&I-G-01") -> GroundedAnswer:
    return GroundedAnswer(
        question=question,
        found=True,
        answer_en=f"In {doc_id}, CO concentration must be less than 50 ppm for 8 hours TWA and 15 minutes exposure.",
        citations=[
            Citation(
                doc_id=doc_id,
                section="5.0 Hazard 1",
                quote="CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
            )
        ],
        agent_path="reasoner",
        verified=True,
        verification_reason="verified_against_retrieved_chunks",
    )


def _sample_chunk(doc_id: str = "QSHE-H-C&I-G-01") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"{doc_id}::5.0_hazard_1_controls",
        doc_id=doc_id,
        title="GAS SYSTEMS",
        department="Instrumentation Department",
        section="5.0 Hazard 1",
        source_tier="hira_verbatim",
        safety_critical=True,
        text="CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
        distance=0.1,
    )


def test_layer3_disk_embedding_cache_persists_and_tracks_hits(tmp_path: Path) -> None:
    emb_cache = DiskEmbeddingCache(cache_dir=tmp_path, persist=True)
    vec1 = emb_cache.get_or_create("What is the Carbon Monoxide limit in QSHE-H-C&I-G-01?")
    assert emb_cache.misses == 1
    assert emb_cache.hits == 0

    vec2 = emb_cache.get_or_create("What is the Carbon Monoxide limit in QSHE-H-C&I-G-01?")
    assert emb_cache.hits == 1
    assert vec1 == vec2

    reloaded = DiskEmbeddingCache(cache_dir=tmp_path, persist=True)
    vec3 = reloaded.get_or_create("What is the Carbon Monoxide limit in QSHE-H-C&I-G-01?")
    assert reloaded.hits == 1
    assert vec3 == vec1


def test_layer2_concept_cache_key_extraction_and_storage(tmp_path: Path) -> None:
    key_pair = extract_hira_concept_key("What is the CO concentration limit in ppm in QSHE-H-C&I-G-01?")
    assert key_pair is not None
    hira_id, concept = key_pair
    assert hira_id == "QSHE-H-C&I-G-01"
    assert "co" in concept
    assert "limit" in concept
    assert "ppm" in concept


def test_layer1_exact_and_semantic_hits_and_safety_guard_rejections(tmp_path: Path) -> None:
    manager = HIRACacheManager(
        cache_dir=tmp_path,
        data_dir=Path("The 36 HIRAs"),
        enabled=True,
        hit_threshold=0.88,
        safety_threshold="0.90",
        ttl_hours=24.0,
        persist=True,
    )

    q_orig = "What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-01?"
    ans = _sample_verified_answer(q_orig)
    stored = manager.store_verified_result(
        question=q_orig,
        answer=ans,
        retrieved_chunks=[_sample_chunk()],
        safety_critical=True,
    )
    assert stored is True

    exact_res = manager.lookup(q_orig, safety_critical=True)
    assert exact_res.status == "hit"
    assert exact_res.layer == "exact"
    assert exact_res.similarity == 1.0
    assert exact_res.answer is not None
    assert "50 ppm" in exact_res.answer.answer_en

    paraphrase_q = "In HIRA 1, what is the safe CO level limit in ppm?"
    sem_res = manager.lookup(paraphrase_q, safety_critical=True)
    assert sem_res.status == "hit"
    assert sem_res.layer == "semantic"
    assert sem_res.similarity >= 0.90

    diff_hira_q = "What is the Carbon Monoxide (CO) concentration limit in ppm in QSHE-H-C&I-G-02?"
    reject_id = manager.lookup(diff_hira_q, safety_critical=True)
    assert reject_id.status == "guard_rejected"
    assert reject_id.guard_reason == "id_mismatch"

    diff_num_q = "Is 100 ppm the Carbon Monoxide (CO) concentration limit in QSHE-H-C&I-G-01?"
    reject_num = manager.lookup(diff_num_q, safety_critical=True)
    assert reject_num.status == "guard_rejected"
    assert reject_num.guard_reason == "number_mismatch"

    negated_q = "Why is Carbon Monoxide (CO) concentration limit not in ppm in QSHE-H-C&I-G-01?"
    reject_neg = manager.lookup(negated_q, safety_critical=True)
    assert reject_neg.status == "guard_rejected"
    assert reject_neg.guard_reason == "negation_mismatch"


def test_write_rules_never_cache_unverified_or_not_found_results(tmp_path: Path) -> None:
    manager = HIRACacheManager(cache_dir=tmp_path, persist=False)

    not_found_ans = GroundedAnswer(
        question="What is the cafeteria menu?",
        found=False,
        answer_en=NOT_FOUND_MESSAGE,
        citations=[],
        verified=True,
    )
    assert manager.store_verified_result("What is the cafeteria menu?", not_found_ans, []) is False

    unverified_ans = _sample_verified_answer("Some question")
    unverified_ans.verified = False
    assert manager.store_verified_result("Some question", unverified_ans, [_sample_chunk()]) is False
    assert manager.get_metrics().answer_entries_count == 0


def test_corpus_hash_mismatch_and_ttl_expiry_guards() -> None:
    cur_hash = compute_corpus_hash(Path("The 36 HIRAs"))
    bad_hash_res = check_cache_safety_guards(
        incoming_question="What is CO limit in QSHE-H-C&I-G-01?",
        entry_question="What is CO limit in QSHE-H-C&I-G-01?",
        entry_source_hash="stale_hash_000",
        entry_created_at=9999999999.0,
        current_corpus_hash=cur_hash,
        ttl_hours=24.0,
    )
    assert bad_hash_res.passed is False
    assert bad_hash_res.reason == "corpus_hash_mismatch"

    expired_res = check_cache_safety_guards(
        incoming_question="What is CO limit in QSHE-H-C&I-G-01?",
        entry_question="What is CO limit in QSHE-H-C&I-G-01?",
        entry_source_hash=cur_hash,
        entry_created_at=100.0,
        current_corpus_hash=cur_hash,
        ttl_hours=1.0,
    )
    assert expired_res.passed is False
    assert expired_res.reason == "ttl_expired"
