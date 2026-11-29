import httpx
import pytest
from fastapi.testclient import TestClient

from voice_intelligence.config import Settings
from voice_intelligence.eval_suite import EVAL_DATASET, run_evaluation
from voice_intelligence.main import create_app
from voice_intelligence.resilience import call_with_retry, request_with_retry
from voice_intelligence.validation import (
    MAX_QUESTION_LENGTH,
    validate_audio_upload,
    validate_question_input,
)


def test_request_with_retry_recovers_from_429_rate_limit_and_503() -> None:
    attempts = 0

    def flaky_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0.01"}, text="Rate limited")
        if attempts == 2:
            return httpx.Response(503, text="Service unavailable")
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(transport=httpx.MockTransport(flaky_handler))
    res = request_with_retry(client, "POST", "https://api.sarvam.ai/translate", max_attempts=3, base_delay_s=0.01)
    assert res.status_code == 200
    assert attempts == 3


def test_call_with_retry_retries_on_rate_limit_exception() -> None:
    calls = 0

    class RateLimitError(Exception):
        status_code = 429

    def flaky_sdk_fn() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise RateLimitError("HTTP 429 rate limit exceeded")
        return "success"

    assert call_with_retry(flaky_sdk_fn, max_attempts=3, base_delay_s=0.01) == "success"
    assert calls == 3


def test_input_validation_rejects_bad_questions_languages_and_audio_files() -> None:
    q, lang = validate_question_input("  What is CO limit? \x00 ", "hi-IN")
    assert q == "What is CO limit?"
    assert lang == "hi-IN"

    with pytest.raises(ValueError, match="exceeds maximum"):
        validate_question_input("a" * (MAX_QUESTION_LENGTH + 1))

    with pytest.raises(ValueError, match="Unsupported language_code"):
        validate_question_input("What is CO limit?", "fr-FR")

    with pytest.raises(ValueError, match="Unsupported audio"):
        validate_audio_upload(b"MZ_FAKE_EXE", filename="payload.exe", content_type="application/x-msdownload")


def test_fastapi_endpoints_return_400_on_validation_failures() -> None:
    app = create_app(settings=Settings(_env_file=None, llm_provider="mock"))
    client = TestClient(app)

    too_long = client.post("/qa/ask", json={"question": "x" * 1050})
    assert too_long.status_code == 400

    bad_lang = client.post("/qa/ask", json={"question": "Valid question?", "language_code": "de-DE"})
    assert bad_lang.status_code == 400

    bad_audio = client.post(
        "/voice/ask",
        files={"file": ("script.exe", b"not_audio", "application/x-msdownload")},
    )
    assert bad_audio.status_code == 400


def test_multilingual_eval_suite_has_18_questions_across_4_languages_and_passes() -> None:
    assert len(EVAL_DATASET) >= 15
    languages = {q.language_code for q in EVAL_DATASET}
    assert len(languages) >= 3
    assert {"en-IN", "hi-IN", "mr-IN", "ta-IN"}.issubset(languages)

    report = run_evaluation(mock_mode=True)
    assert report.total_questions == 18
    assert report.source_accuracy == 1.0
    assert report.path_accuracy == 1.0
    assert "router" in report.stage_latency_ms
    assert "retrieval" in report.stage_latency_ms
    assert "verifier" in report.stage_latency_ms
    assert "translate_back" in report.stage_latency_ms
