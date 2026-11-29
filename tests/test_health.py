from fastapi.testclient import TestClient

from voice_intelligence import __version__
from voice_intelligence.config import Settings
from voice_intelligence.main import create_app


def test_health_endpoint_returns_expected_config() -> None:
    test_settings = Settings(
        _env_file=None,
        app_env="test",
        llm_provider="sarvam",
        sarvam_api_key="test_secret_key_do_not_expose",
        openai_api_key="sk_openai_secret_do_not_expose",
    )
    app = create_app(settings=test_settings)
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == "ok"
    assert payload["version"] == __version__
    assert payload["environment"] == "test"
    assert payload["llm_provider"] == "sarvam"
    assert payload["fast_model"] == "sarvam-105b-conversations"
    assert payload["reasoner_model"] == "sarvam-105b-conversations"
    assert payload["sarvam_stt_model"] == "saaras:v3"
    assert payload["sarvam_tts_model"] == "bulbul:v3"
    assert payload["sarvam_key_configured"] is True
    assert payload["openai_key_configured"] is True
    assert "test_secret_key_do_not_expose" not in response.text
    assert "sk_openai_secret_do_not_expose" not in response.text
