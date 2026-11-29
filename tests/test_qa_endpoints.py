import base64
import json
from pathlib import Path
from typing import Any

import httpx
from fastapi.testclient import TestClient

from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.config import Settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.main import create_app
from voice_intelligence.qa import NOT_FOUND_MESSAGE
from voice_intelligence.store import HIRAChromaStore
from voice_intelligence.translate import SarvamTranslator
from voice_intelligence.voice import SarvamVoiceClient, generate_silent_wav_bytes


def _build_test_dependencies() -> tuple[SarvamVoiceClient, HIRAOrchestrator, SarvamTranslator]:
    sample_wav = generate_silent_wav_bytes(duration_ms=50)
    encoded_wav = base64.b64encode(sample_wav).decode("ascii")

    def sarvam_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "req_stt_qa",
                    "transcript": "What is the Carbon Monoxide limit in ppm in QSHE-H-C&I-G-01?",
                    "language_code": "hi-IN",
                },
            )
        if request.url.path == "/translate":
            body = json.loads(request.content.decode("utf-8"))
            return httpx.Response(
                200,
                json={
                    "request_id": "req_tr_qa",
                    "translated_text": f"अनुवाद: {body['input']}",
                    "source_language_code": "en-IN",
                },
            )
        if request.url.path == "/text-to-speech":
            return httpx.Response(
                200,
                json={"request_id": "req_tts_qa", "audios": [encoded_wav]},
            )
        return httpx.Response(404)

    settings = Settings(_env_file=None, sarvam_api_key="test_key", llm_provider="mock")
    http_client = httpx.Client(transport=httpx.MockTransport(sarvam_handler))
    voice_client = SarvamVoiceClient(settings=settings, http_client=http_client)
    translator = SarvamTranslator(settings=settings, http_client=http_client)

    store = HIRAChromaStore(collection_name="test_endpoint_qa", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=3, store=store)

    def llm_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        return {
            "found": True,
            "answer_en": "In QSHE-H-C&I-G-01, CO concentration should be less than 50 ppm for 8 hours TWA.",
            "citations": [
                {
                    "doc_id": "QSHE-H-C&I-G-01",
                    "section": "5.0 Hazard 1 (Exposure to leakage of gases) & Existing Controls",
                    "quote": "CO concentration should be less than 50 ppm, for 8 hours working Time WeightedAverage (TWA).",
                }
            ],
        }

    llm_client = ConfigurableLLMClient(settings=settings, custom_responder=llm_responder)
    orchestrator = HIRAOrchestrator(store=store, llm_client=llm_client)
    return voice_client, orchestrator, translator


def test_post_qa_ask_endpoint_returns_verified_answer_and_citations() -> None:
    voice_client, orchestrator, translator = _build_test_dependencies()
    app = create_app(
        settings=Settings(_env_file=None, sarvam_api_key="test_key"),
        voice_client=voice_client,
        orchestrator=orchestrator,
        translator=translator,
    )
    client = TestClient(app)

    res = client.post(
        "/qa/ask",
        json={"question": "What is the Carbon Monoxide limit in ppm in QSHE-H-C&I-G-01?"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["found"] is True
    assert data["verified"] is True
    assert data["agent_path"] == "reasoner"
    assert "50 ppm" in data["answer_en"]
    assert data["citations"][0]["doc_id"] == "QSHE-H-C&I-G-01"


def test_post_qa_ask_endpoint_returns_not_found_on_unprovided_part_b_question() -> None:
    voice_client, orchestrator, translator = _build_test_dependencies()
    app = create_app(
        settings=Settings(_env_file=None, sarvam_api_key="test_key"),
        voice_client=voice_client,
        orchestrator=orchestrator,
        translator=translator,
    )
    client = TestClient(app)

    res = client.post(
        "/qa/ask",
        json={"question": "Who is the approver of QSHE-H-C&I-G-01 and what is the review interval?"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["found"] is False
    assert data["answer_en"] == NOT_FOUND_MESSAGE
    assert data["citations"] == []


def test_post_voice_ask_endpoint_runs_stt_agents_verifier_and_tts() -> None:
    voice_client, orchestrator, translator = _build_test_dependencies()
    app = create_app(
        settings=Settings(_env_file=None, sarvam_api_key="test_key"),
        voice_client=voice_client,
        orchestrator=orchestrator,
        translator=translator,
    )
    client = TestClient(app)

    wav_bytes = generate_silent_wav_bytes(duration_ms=50)
    res = client.post(
        "/voice/ask",
        files={"file": ("worker.wav", wav_bytes, "audio/wav")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["transcript_en"] == "What is the Carbon Monoxide limit in ppm in QSHE-H-C&I-G-01?"
    assert data["detected_language_code"] == "hi-IN"
    assert data["found"] is True
    assert data["verified"] is True
    assert data["agent_path"] == "reasoner"
    assert "50 ppm" in data["answer_en"]
    assert "50 ppm" in data["translated_answer"]
    assert base64.b64decode(data["audio_base64"]).startswith(b"RIFF")
