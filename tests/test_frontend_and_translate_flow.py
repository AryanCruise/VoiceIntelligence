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
from voice_intelligence.store import HIRAChromaStore
from voice_intelligence.translate import SarvamTranslator
from voice_intelligence.voice import SarvamVoiceClient, generate_silent_wav_bytes


def _build_full_phase5_6_app() -> TestClient:
    sample_wav = generate_silent_wav_bytes(duration_ms=50)
    encoded_wav = base64.b64encode(sample_wav).decode("ascii")

    def sarvam_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "req_stt_hi",
                    "transcript": "What is the Carbon Monoxide limit in ppm in QSHE-H-C&I-G-01?",
                    "language_code": "hi-IN",
                },
            )
        if request.url.path == "/translate":
            body = json.loads(request.content.decode("utf-8"))
            assert body["target_language_code"] == "hi-IN"
            masked = body["input"]
            return httpx.Response(
                200,
                json={
                    "request_id": "req_tr_hi",
                    "translated_text": f"हिंदी उत्तर: {masked}",
                    "source_language_code": "en-IN",
                },
            )
        if request.url.path == "/text-to-speech":
            body = json.loads(request.content.decode("utf-8"))
            assert body["language_code"] == "hi-IN"
            assert "QSHE-H-C&I-G-01" in body["text"]
            assert "50 ppm" in body["text"]
            return httpx.Response(
                200,
                json={"request_id": "req_tts_hi", "audios": [encoded_wav]},
            )
        return httpx.Response(404)

    settings = Settings(_env_file=None, sarvam_api_key="test_key", llm_provider="mock")
    transport = httpx.MockTransport(sarvam_handler)
    http_client = httpx.Client(transport=transport)

    voice_client = SarvamVoiceClient(settings=settings, http_client=http_client)
    translator = SarvamTranslator(settings=settings, http_client=http_client)

    store = HIRAChromaStore(collection_name="test_phase5_6", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=3, store=store)

    def llm_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        return {
            "found": True,
            "answer_en": "In QSHE-H-C&I-G-01, CO concentration should be less than 50 ppm for 15 minutes.",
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

    app = create_app(
        settings=settings,
        voice_client=voice_client,
        orchestrator=orchestrator,
        translator=translator,
    )
    return TestClient(app)


def test_frontend_get_root_renders_push_to_talk_ui() -> None:
    client = _build_full_phase5_6_app()
    res = client.get("/")
    assert res.status_code == 200
    html = res.text
    assert "Plant Voice Intelligence" in html
    assert "pttBtn" in html
    assert "transcriptBox" in html
    assert "citationsBox" in html
    assert "pathBadge" in html
    assert "NotAllowedError" in html


def test_voice_ask_translates_back_with_glossary_and_synthesizes_in_user_language() -> None:
    client = _build_full_phase5_6_app()
    wav_bytes = generate_silent_wav_bytes(duration_ms=50)
    res = client.post(
        "/voice/ask",
        files={"file": ("worker_hi.wav", wav_bytes, "audio/wav")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["detected_language_code"] == "hi-IN"
    assert data["found"] is True
    assert data["verified"] is True
    assert data["agent_path"] == "reasoner"
    assert " हिंदी उत्तर:" in f" {data['translated_answer']}"
    assert "QSHE-H-C&I-G-01" in data["translated_answer"]
    assert "50 ppm" in data["translated_answer"]
    assert "15 minutes" in data["translated_answer"]
    assert "QSHE-H-C&I-G-01" in data["protected_terms"]
    assert "50 ppm" in data["protected_terms"]
    assert "translate_back" in data["timings_ms"]
    assert "tts" in data["timings_ms"]
