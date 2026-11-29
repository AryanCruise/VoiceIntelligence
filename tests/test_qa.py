from pathlib import Path
from typing import Any

from voice_intelligence.config import Settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.qa import NOT_FOUND_MESSAGE, GroundedQAEngine
from voice_intelligence.store import HIRAChromaStore


def _build_test_store() -> HIRAChromaStore:
    store = HIRAChromaStore(collection_name="test_qa_store", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=5, store=store)
    return store


def test_grounded_qa_answers_fixed_co_limit_question_with_citation() -> None:
    store = _build_test_store()

    def responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        assert "QSHE-H-C&I-G-01" in user_prompt
        assert "50 ppm" in user_prompt
        return {
            "found": True,
            "answer_en": (
                "According to QSHE-H-C&I-G-01 (5.0 Hazard 1), CO concentration should be less than "
                "50 ppm for an 8 hours working Time Weighted Average (TWA), and exposure time must "
                "be limited to 15 minutes."
            ),
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "5.0 Hazard 1 (Exposure to leakage of gases) & Existing Controls",
                    "quote": "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
                }
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=responder,
    )
    engine = GroundedQAEngine(store=store, llm_client=llm)

    res = engine.ask("What is the Carbon Monoxide (CO) concentration limit in ppm and exposure time for gas transmitters?")
    assert res.found is True
    assert "50 ppm" in res.answer_en
    assert "15 minutes" in res.answer_en
    assert len(res.citations) == 1
    assert res.citations[0].doc_id == "QSHE-H-C&I-G-01"
    assert "retrieval" in res.timings_ms
    assert "llm_generate" in res.timings_ms


def test_grounded_qa_answers_fixed_steam_service_guidelines_question() -> None:
    store = _build_test_store()

    def responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        assert "QSHE-H-C&I-G-02" in user_prompt
        return {
            "found": True,
            "answer_en": (
                "For steam service field instruments in QSHE-H-C&I-G-02, the required guidelines are "
                "SG-04 (Permit to work operation & maintenance) and SG-18 (Management of PPEs)."
            ),
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-02",
                    "section": "6.0 Legal Requirements, 7.0 Safety Guidelines & 8.0 Risk Assessment",
                    "quote": "a) Safety Guidelines for Iron & Steel Industry (Permit to work operation & maintenance: SG-04).",
                }
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=responder,
    )
    engine = GroundedQAEngine(store=store, llm_client=llm)

    res = engine.ask("Which safety guidelines apply to maintenance of field instruments in steam services in QSHE-H-C&I-G-02?")
    assert res.found is True
    assert "SG-04" in res.answer_en
    assert "SG-18" in res.answer_en
    assert res.citations[0].doc_id == "QSHE-H-C&I-G-02"


def test_grounded_qa_returns_explicit_not_found_for_out_of_domain_and_part_b_missing() -> None:
    store = _build_test_store()
    llm = ConfigurableLLMClient(settings=Settings(_env_file=None, llm_provider="mock"))
    engine = GroundedQAEngine(store=store, llm_client=llm)

    out_of_domain = engine.ask("What is the cafeteria lunch menu on Friday?")
    assert out_of_domain.found is False
    assert out_of_domain.answer_en == NOT_FOUND_MESSAGE
    assert out_of_domain.citations == []

    part_b_gap = engine.ask("Who is the approver of QSHE-H-C&I-G-01 and what is the review interval?")
    assert part_b_gap.found is False
    assert part_b_gap.answer_en == NOT_FOUND_MESSAGE
    assert part_b_gap.citations == []
