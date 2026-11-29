"""Unit tests for Sarvam AI STT (saaras:v3 translate mode), Bulbul TTS, and voice loop."""

import base64
import json

import httpx
import pytest

from voice_intelligence.config import Settings
from voice_intelligence.voice import (
    SarvamAPIError,
    SarvamVoiceClient,
    generate_silent_wav_bytes,
)


def _make_test_settings() -> Settings:
    return Settings(
        _env_file=None,
        sarvam_api_key="test_sarvam_key_123",
        sarvam_base_url="https://api.sarvam.ai",
        sarvam_stt_model="saaras:v3",
        sarvam_tts_model="bulbul:v2",
        sarvam_tts_speaker="anushka",
    )


def test_speech_to_english_sends_saaras_v3_translate_request() -> None:
    """speech_to_english should POST multipart audio with model='saaras:v3' and mode='translate'."""
    captured_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        assert request.url == httpx.URL("https://api.sarvam.ai/speech-to-text")
        assert request.headers["api-subscription-key"] == "test_sarvam_key_123"
        body_text = request.content.decode("latin-1")
        assert 'name="model"' in body_text
        assert "saaras:v3" in body_text
        assert 'name="mode"' in body_text
        assert "translate" in body_text
        return httpx.Response(
            200,
            json={
                "request_id": "req_stt_101",
                "transcript": "Check CO concentration before isolating impulse lines.",
                "language_code": "hi-IN",
                "language_probability": 0.97,
            },
        )

    transport = httpx.MockTransport(handler)
    client = SarvamVoiceClient(
        settings=_make_test_settings(),
        http_client=httpx.Client(transport=transport),
    )

    result = client.speech_to_english(b"RIFF_FAKE_WAV_BYTES", filename="worker.wav")
    assert len(captured_requests) == 1
    assert result.transcript == "Check CO concentration before isolating impulse lines."
    assert result.detected_language_code == "hi-IN"
    assert result.language_probability == 0.97
    assert result.request_id == "req_stt_101"


def test_text_to_speech_sends_bulbul_request_and_decodes_audio() -> None:
    """text_to_speech should POST JSON to /text-to-speech and return base64 WAV audio."""
    sample_wav = generate_silent_wav_bytes(duration_ms=50)
    encoded_wav = base64.b64encode(sample_wav).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://api.sarvam.ai/text-to-speech")
        assert request.headers["api-subscription-key"] == "test_sarvam_key_123"
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["text"] == "CO limit is 50 ppm TWA."
        assert payload["language_code"] == "en-IN"
        assert payload["target_language_code"] == "en-IN"
        assert payload["model"] == "bulbul:v2"
        assert payload["speaker"] == "anushka"
        return httpx.Response(
            200,
            json={
                "request_id": "req_tts_202",
                "audios": [encoded_wav],
            },
        )

    transport = httpx.MockTransport(handler)
    client = SarvamVoiceClient(
        settings=_make_test_settings(),
        http_client=httpx.Client(transport=transport),
    )

    tts_result = client.text_to_speech("CO limit is 50 ppm TWA.", language_code="en-IN")
    assert tts_result.request_id == "req_tts_202"
    assert tts_result.audio_bytes == sample_wav


def test_run_echo_voice_loop_end_to_end_with_mocked_transport() -> None:
    """run_echo_voice_loop should chain STT translate -> echo reply -> TTS audio and record timings."""
    sample_wav = generate_silent_wav_bytes(duration_ms=50)
    encoded_wav = base64.b64encode(sample_wav).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "req_stt_303",
                    "transcript": "Isolate the transmitter from process line.",
                    "language_code": "mr-IN",
                },
            )
        if request.url.path == "/text-to-speech":
            payload = json.loads(request.content.decode("utf-8"))
            assert payload["text"] == "You said: Isolate the transmitter from process line."
            return httpx.Response(
                200,
                json={"request_id": "req_tts_304", "audios": [encoded_wav]},
            )
        return httpx.Response(404)

    client = SarvamVoiceClient(
        settings=_make_test_settings(),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    loop_res = client.run_echo_voice_loop(sample_wav, filename="query.wav")
    assert loop_res.transcript_en == "Isolate the transmitter from process line."
    assert loop_res.detected_language_code == "mr-IN"
    assert loop_res.reply_text == "You said: Isolate the transmitter from process line."
    assert loop_res.audio_base64 == encoded_wav
    assert "stt_translate" in loop_res.timings_ms
    assert "tts" in loop_res.timings_ms


def test_sarvam_error_handling_and_missing_key() -> None:
    """SarvamVoiceClient should raise SarvamAPIError on missing API key or HTTP 403/500."""
    no_key_client = SarvamVoiceClient(settings=Settings(_env_file=None, sarvam_api_key=""))
    with pytest.raises(SarvamAPIError, match="SARVAM_API_KEY is missing"):
        no_key_client.speech_to_english(b"audio")

    def error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text='{"error":"Forbidden: Invalid subscription key"}')

    client = SarvamVoiceClient(
        settings=_make_test_settings(),
        http_client=httpx.Client(transport=httpx.MockTransport(error_handler)),
    )
    with pytest.raises(SarvamAPIError) as exc_info:
        client.speech_to_english(b"audio")
    assert exc_info.value.status_code == 403
