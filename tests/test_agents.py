from pathlib import Path
from typing import Any

from voice_intelligence.agents import HIRAOrchestrator, RouterAgent
from voice_intelligence.config import Settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.qa import NOT_FOUND_MESSAGE
from voice_intelligence.store import HIRAChromaStore


def _build_orchestrator_store() -> HIRAChromaStore:
    store = HIRAChromaStore(collection_name="test_agents_store", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=5, store=store)
    return store


def test_router_agent_routes_simple_vs_safety_critical_and_multistep() -> None:
    router = RouterAgent()

    fast_decision = router.route("What is the scope and department of QSHE-H-C&I-G-01?")
    assert fast_decision.path == "fast"
    assert fast_decision.safety_critical is False

    safety_decision = router.route(
        "What is the safe Carbon Monoxide (CO) limit in ppm and what isolation controls are required before maintenance?"
    )
    assert safety_decision.path == "reasoner"
    assert safety_decision.safety_critical is True
    assert len(safety_decision.sub_queries) >= 2


def test_orchestrator_fast_path_executes_and_verifies_supported_answer() -> None:
    store = _build_orchestrator_store()

    def responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        return {
            "found": True,
            "answer_en": "QSHE-H-C&I-G-01 applies to all zones of the plant under the Instrumentation Department.",
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "1.0 Activity, 2.0 Scope & 3.0 Personnel at Risk",
                    "quote": "2.0 Scope / Applicability: all zones of the plant",
                }
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=responder,
    )
    orchestrator = HIRAOrchestrator(store=store, llm_client=llm)

    res = orchestrator.answer_question("What is the scope of QSHE-H-C&I-G-01?")
    assert res.agent_path == "fast"
    assert res.found is True
    assert res.verified is True
    assert "all zones of the plant" in res.answer_en
    assert res.citations[0].doc_id == "QSHE-H-C&I-G-01"


def test_orchestrator_reasoner_path_executes_multi_section_and_verifies() -> None:
    store = _build_orchestrator_store()

    def responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        assert "5.0 Hazard 1" in user_prompt
        assert "6.0 Legal Requirements" in user_prompt
        return {
            "found": True,
            "answer_en": (
                "In QSHE-H-C&I-G-01, CO concentration should be less than 50 ppm for 8 hours working "
                "Time Weighted Average (TWA) per the Factories Act 1948 and SG-21, exposure is limited "
                "to 15 minutes, and Hazard 1 is rated RAL - 4."
            ),
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "5.0 Hazard 1 (Exposure to leakage of gases) & Existing Controls",
                    "quote": "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
                },
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "6.0 Legal Requirements, 7.0 Safety Guidelines & 8.0 Risk Assessment",
                    "quote": "The second Schedule of the Factories Act 1948, Carbon Mono Oxide gas 50 ppm TWA.",
                },
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=responder,
    )
    orchestrator = HIRAOrchestrator(store=store, llm_client=llm)

    res = orchestrator.answer_question(
        "What is the Carbon Monoxide limit in ppm, legal requirement, and RAL rating in QSHE-H-C&I-G-01?"
    )
    assert res.agent_path == "reasoner"
    assert res.found is True
    assert res.verified is True
    assert "50 ppm" in res.answer_en
    assert "RAL - 4" in res.answer_en
    assert len(res.citations) == 2


def test_verifier_rejects_hallucinated_safety_number_and_overrides_to_not_found() -> None:
    store = _build_orchestrator_store()

    def hallucinating_number_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        return {
            "found": True,
            "answer_en": "In QSHE-H-C&I-G-01, CO concentration should be less than 250 ppm for 45 minutes.",
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "5.0 Hazard 1 (Exposure to leakage of gases) & Existing Controls",
                    "quote": "CO concentration should be less than 50 ppm",
                }
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=hallucinating_number_responder,
    )
    orchestrator = HIRAOrchestrator(store=store, llm_client=llm)

    res = orchestrator.answer_question("What is the safe CO concentration limit in ppm in QSHE-H-C&I-G-01?")
    assert res.verified is False
    assert res.found is False
    assert res.answer_en == NOT_FOUND_MESSAGE
    assert res.citations == []
    assert "R5_R7_unsupported_number_or_code" in res.verification_reason


def test_verifier_rejects_unsupported_fabrications_and_overrides_to_not_found() -> None:
    store = _build_orchestrator_store()

    def unsupported_claim_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        return {
            "found": True,
            "answer_en": (
                "Isolate the transmitter from the process line. "
                "You may attach a copper jumper wire across the terminal block to bypass the interlock."
            ),
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "5.0 Hazard 1 (Exposure to leakage of gases) & Existing Controls",
                    "quote": "Isolate the transmitter from process line before start of the job.",
                }
            ],
        }

    llm = ConfigurableLLMClient(
        settings=Settings(_env_file=None, llm_provider="mock"),
        custom_responder=unsupported_claim_responder,
    )
    orchestrator = HIRAOrchestrator(store=store, llm_client=llm)

    res = orchestrator.answer_question("How do I isolate the gas transmitter in QSHE-H-C&I-G-01?")
    assert res.verified is False
    assert res.found is False
    assert res.answer_en == NOT_FOUND_MESSAGE
    assert res.citations == []
    assert "unsupported_claim" in res.verification_reason
