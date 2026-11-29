import base64
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.config import Settings
from voice_intelligence.ingest import ingest_hiras
from voice_intelligence.llm import ConfigurableLLMClient
from voice_intelligence.main import create_app
from voice_intelligence.store import HIRAChromaStore
from voice_intelligence.translate import SarvamTranslator
from voice_intelligence.validation import validate_image_upload
from voice_intelligence.vision import (
    ImageVectorAnalyzer,
    create_synthetic_plant_image_bytes,
)
from voice_intelligence.voice import SarvamVoiceClient


def test_image_vector_analyzer_converts_image_to_64d_unit_vector_and_matches_hira() -> None:
    store = HIRAChromaStore(collection_name="test_vision_store", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=5, store=store)

    analyzer = ImageVectorAnalyzer(store=store)

    yellow_gas_img = create_synthetic_plant_image_bytes(color_rgb=(245, 200, 20))
    ctx_gas = analyzer.analyze_image(yellow_gas_img, filename="co_gas_transmitter.png")

    assert ctx_gas.vector_dim == 64
    assert len(ctx_gas.image_vector) == 64
    assert len(ctx_gas.vector_preview) == 8
    assert 0.99 <= ctx_gas.vector_norm <= 1.01
    assert "QSHE-H-C&I-G-01" in ctx_gas.matched_doc_ids
    assert "50 ppm" in ctx_gas.detected_cues
    assert ctx_gas.dominant_signals["yellow_amber_hazard_ratio"] > 0.3

    red_steam_img = create_synthetic_plant_image_bytes(color_rgb=(230, 45, 45))
    ctx_steam = analyzer.analyze_image(red_steam_img, filename="steam_valve.png")

    assert ctx_steam.vector_dim == 64
    assert "QSHE-H-C&I-G-02" in ctx_steam.matched_doc_ids
    assert "Steam services" in ctx_steam.detected_cues
    assert ctx_steam.dominant_signals["red_thermal_ratio"] > 0.3


def test_validate_image_upload_rejects_invalid_formats() -> None:
    png_bytes = create_synthetic_plant_image_bytes()
    validate_image_upload(png_bytes, filename="gauge.png", content_type="image/png")

    with pytest.raises(ValueError, match="empty"):
        validate_image_upload(b"", filename="empty.png")

    with pytest.raises(ValueError, match="Unsupported image"):
        validate_image_upload(b"bad_data", filename="script.bat", content_type="application/x-bat")


def test_qa_ask_endpoint_uses_inserted_image_vector_context() -> None:
    settings = Settings(_env_file=None, llm_provider="mock")
    store = HIRAChromaStore(collection_name="test_vision_qa_endpoint", in_memory=True)
    ingest_hiras(data_dir=Path("The 36 HIRAs"), limit=3, store=store)

    def llm_responder(sys_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        assert "QSHE-H-C&I-G-01" in user_prompt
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

    orchestrator = HIRAOrchestrator(
        store=store,
        llm_client=ConfigurableLLMClient(settings=settings, custom_responder=llm_responder),
    )
    app = create_app(
        settings=settings,
        voice_client=SarvamVoiceClient(settings=settings, mock_mode=True),
        orchestrator=orchestrator,
        translator=SarvamTranslator(settings=settings, mock_mode=True),
    )
    client = TestClient(app)

    img_bytes = create_synthetic_plant_image_bytes(color_rgb=(245, 200, 20))
    img_b64 = "data:image/png;base64," + base64.b64encode(img_bytes).decode("ascii")

    res = client.post(
        "/qa/ask",
        json={
            "question": "",
            "image_base64": img_b64,
            "image_filename": "co_gas_transmitter.png",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["found"] is True
    assert data["verified"] is True
    assert data["image_context"] is not None
    assert data["image_context"]["vector_dim"] == 64
    assert "QSHE-H-C&I-G-01" in data["image_context"]["matched_doc_ids"]
    assert "image_vectorize" in data["timings_ms"]
