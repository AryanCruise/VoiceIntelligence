"""Unit tests for POST /voice/echo endpoint and voice CLI with mocked Sarvam calls."""

import base64
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from voice_intelligence.cli import execute_voice_cli
from voice_intelligence.config import Settings
from voice_intelligence.main import create_app
from voice_intelligence.voice import SarvamVoiceClient, generate_silent_wav_bytes


def _build_mocked_voice_client() -> SarvamVoiceClient:
    sample_wav = generate_silent_wav_bytes(duration_ms=50)
    encoded_wav = base64.b64encode(sample_wav).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "request_id": "req_stt_endpoint",
                    "transcript": "What PPE is needed for gas transmitter maintenance?",
                    "language_code": "hi-IN",
                },
            )
        if request.url.path == "/text-to-speech":
            return httpx.Response(
                200,
                json={
                    "request_id": "req_tts_endpoint",
                    "audios": [encoded_wav],
                },
            )
        return httpx.Response(404)

    settings = Settings(_env_file=None, sarvam_api_key="test_key")
    return SarvamVoiceClient(
        settings=settings,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_post_voice_echo_endpoint_returns_transcript_and_audio() -> None:
    """POST /voice/echo should accept audio upload and return transcript, echo reply, and base64 TTS."""
    mock_client = _build_mocked_voice_client()
    app = create_app(
        settings=Settings(_env_file=None, sarvam_api_key="test_key"),
        voice_client=mock_client,
    )
    client = TestClient(app)

    wav_bytes = generate_silent_wav_bytes(duration_ms=50)
    response = client.post(
        "/voice/echo",
        files={"file": ("worker_query.wav", wav_bytes, "audio/wav")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["transcript_en"] == "What PPE is needed for gas transmitter maintenance?"
    assert data["detected_language_code"] == "hi-IN"
    assert data["reply_text"] == "You said: What PPE is needed for gas transmitter maintenance?"
    assert base64.b64decode(data["audio_base64"]).startswith(b"RIFF")
    assert "stt_translate" in data["timings_ms"]
    assert "tts" in data["timings_ms"]


def test_post_voice_echo_rejects_empty_audio() -> None:
    """POST /voice/echo should return HTTP 400 when uploaded file is empty."""
    mock_client = _build_mocked_voice_client()
    app = create_app(
        settings=Settings(_env_file=None, sarvam_api_key="test_key"),
        voice_client=mock_client,
    )
    client = TestClient(app)

    response = client.post(
        "/voice/echo",
        files={"file": ("empty.wav", b"", "audio/wav")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_voice_cli_reads_input_and_writes_output_wav(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CLI should read input WAV, call voice loop, write output WAV, and print JSON summary."""
    input_wav = tmp_path / "in.wav"
    output_wav = tmp_path / "out.wav"
    input_wav.write_bytes(generate_silent_wav_bytes(duration_ms=50))

    mock_client = _build_mocked_voice_client()
    result = execute_voice_cli(
        ["--input", str(input_wav), "--output", str(output_wav)],
        voice_client=mock_client,
    )

    assert result.transcript_en == "What PPE is needed for gas transmitter maintenance?"
    assert output_wav.exists()
    assert output_wav.read_bytes().startswith(b"RIFF")

    captured = capsys.readouterr().out
    parsed_stdout = json.loads(captured[captured.index("{") :])
    assert parsed_stdout["transcript_en"] == result.transcript_en
    assert parsed_stdout["detected_language_code"] == "hi-IN"
