"""Sarvam AI Speech-to-Text (saaras:v3 translate mode) and Text-to-Speech (Bulbul) client.

Endpoints verified against docs.sarvam.ai:
- POST https://api.sarvam.ai/speech-to-text (multipart/form-data: file, model="saaras:v3", mode="translate")
- POST https://api.sarvam.ai/text-to-speech (application/json: text, language_code, target_language_code, model, speaker)
- Authentication header: api-subscription-key
"""

from __future__ import annotations

import base64
import io
import wave
from typing import Any

import httpx
from pydantic import BaseModel, Field

from voice_intelligence.config import Settings, get_settings
from voice_intelligence.logging_utils import StageTimer, get_logger

logger = get_logger("voice")


class SarvamAPIError(RuntimeError):
    """Raised when Sarvam AI returns a non-200 HTTP response or invalid payload."""

    def __init__(self, message: str, status_code: int | None = None, response_body: str = "") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class STTResult(BaseModel):
    """Result from Sarvam speech-to-text in translate mode (Indic audio -> English text)."""

    transcript: str = Field(description="Translated English transcript of the spoken audio")
    detected_language_code: str = Field(
        default="en-IN",
        description="BCP-47 language code detected from the input speech (e.g., hi-IN, mr-IN, ta-IN)",
    )
    language_probability: float | None = Field(
        default=None,
        description="Confidence score of language detection if returned by Sarvam",
    )
    request_id: str | None = Field(default=None, description="Sarvam API request identifier")


class TTSResult(BaseModel):
    """Result from Sarvam Bulbul text-to-speech synthesis."""

    audio_base64: str = Field(description="Base64-encoded WAV audio payload")
    language_code: str = Field(default="en-IN", description="BCP-47 language code synthesized")
    request_id: str | None = Field(default=None, description="Sarvam API request identifier")

    @property
    def audio_bytes(self) -> bytes:
        """Decode the base64 audio payload into raw WAV bytes."""
        return base64.b64decode(self.audio_base64)


class VoiceLoopResult(BaseModel):
    """Output of the Phase 1 end-to-end voice echo loop."""

    transcript_en: str = Field(description="English transcript from STT translate mode")
    detected_language_code: str = Field(description="Detected input language code")
    reply_text: str = Field(description="Echo reply text sent to TTS")
    audio_base64: str = Field(description="Base64-encoded WAV audio response")
    timings_ms: dict[str, float] = Field(
        default_factory=dict,
        description="Per-stage latency measurements in milliseconds",
    )


def generate_silent_wav_bytes(duration_ms: int = 200, sample_rate: int = 16000) -> bytes:
    """Create a small valid 16-bit mono PCM WAV byte buffer for CLI smoke tests and offline mocks."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * num_samples)
    return buf.getvalue()


class SarvamVoiceClient:
    """HTTP client wrapper for Sarvam AI saaras:v3 STT (translate mode) and Bulbul TTS."""

    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.Client | None = None,
        mock_mode: bool = False,
    ) -> None:
        self.settings = settings or get_settings()
        self._http_client = http_client
        self.mock_mode = mock_mode

    def _headers(self) -> dict[str, str]:
        if not self.mock_mode and not self.settings.has_sarvam_key():
            raise SarvamAPIError(
                "SARVAM_API_KEY is missing or set to placeholder. Set SARVAM_API_KEY in .env or use mock_mode=True."
            )
        return {
            "api-subscription-key": self.settings.sarvam_api_key,
        }

    def speech_to_english(
        self,
        audio_bytes: bytes,
        filename: str = "input.wav",
        content_type: str = "audio/wav",
        language_code: str | None = None,
    ) -> STTResult:
        """Transcribe and translate Indic/code-mixed speech directly to English using saaras:v3."""
        if not audio_bytes:
            raise ValueError("audio_bytes cannot be empty")

        if self.mock_mode:
            return STTResult(
                transcript="What is the safe carbon monoxide limit for instrument maintenance?",
                detected_language_code=language_code or "hi-IN",
                language_probability=0.99,
                request_id="mock-stt-req-001",
            )

        url = f"{self.settings.sarvam_base_url.rstrip('/')}/speech-to-text"
        form_data: dict[str, str] = {
            "model": self.settings.sarvam_stt_model,
            "mode": "translate",
        }
        if language_code:
            form_data["language_code"] = language_code

        files = {
            "file": (filename, audio_bytes, content_type),
        }

        if self._http_client is not None:
            response = self._http_client.post(url, headers=self._headers(), data=form_data, files=files)
        else:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, headers=self._headers(), data=form_data, files=files)

        if response.status_code != 200:
            logger.error("Sarvam STT failed: status=%s body=%s", response.status_code, response.text)
            raise SarvamAPIError(
                f"Sarvam STT request failed with HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response_body=response.text,
            )

        payload: dict[str, Any] = response.json()
        transcript = str(payload.get("transcript", "")).strip()
        detected_lang = str(payload.get("language_code") or language_code or "en-IN")
        return STTResult(
            transcript=transcript,
            detected_language_code=detected_lang,
            language_probability=payload.get("language_probability"),
            request_id=payload.get("request_id"),
        )

    def text_to_speech(
        self,
        text: str,
        language_code: str = "en-IN",
        speaker: str | None = None,
    ) -> TTSResult:
        """Synthesize spoken audio using Sarvam Bulbul TTS."""
        cleaned_text = text.strip()
        if not cleaned_text:
            raise ValueError("text for TTS cannot be empty")

        if self.mock_mode:
            wav_bytes = generate_silent_wav_bytes(duration_ms=150)
            return TTSResult(
                audio_base64=base64.b64encode(wav_bytes).decode("ascii"),
                language_code=language_code,
                request_id="mock-tts-req-001",
            )

        url = f"{self.settings.sarvam_base_url.rstrip('/')}/text-to-speech"
        body: dict[str, Any] = {
            "text": cleaned_text,
            "language_code": language_code,
            "target_language_code": language_code,
            "model": self.settings.sarvam_tts_model,
            "speaker": speaker or self.settings.sarvam_tts_speaker,
        }

        headers = {**self._headers(), "Content-Type": "application/json"}
        if self._http_client is not None:
            response = self._http_client.post(url, headers=headers, json=body)
        else:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, headers=headers, json=body)

        if response.status_code != 200:
            logger.error("Sarvam TTS failed: status=%s body=%s", response.status_code, response.text)
            raise SarvamAPIError(
                f"Sarvam TTS request failed with HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response_body=response.text,
            )

        payload: dict[str, Any] = response.json()
        audios = payload.get("audios") or []
        if not audios or not isinstance(audios[0], str):
            raise SarvamAPIError(
                "Sarvam TTS response missing 'audios' base64 list",
                status_code=response.status_code,
                response_body=response.text,
            )

        return TTSResult(
            audio_base64=audios[0],
            language_code=language_code,
            request_id=payload.get("request_id"),
        )

    def run_echo_voice_loop(
        self,
        audio_bytes: bytes,
        filename: str = "input.wav",
        content_type: str = "audio/wav",
    ) -> VoiceLoopResult:
        """Execute Phase 1 voice loop: audio in -> English text -> echo reply -> TTS audio out."""
        timings: dict[str, float] = {}

        with StageTimer("stt_translate", timings=timings):
            stt_res = self.speech_to_english(
                audio_bytes=audio_bytes,
                filename=filename,
                content_type=content_type,
            )

        reply_text = f"You said: {stt_res.transcript}"

        with StageTimer("tts", timings=timings):
            tts_res = self.text_to_speech(
                text=reply_text,
                language_code="en-IN",
            )

        return VoiceLoopResult(
            transcript_en=stt_res.transcript,
            detected_language_code=stt_res.detected_language_code,
            reply_text=reply_text,
            audio_base64=tts_res.audio_base64,
            timings_ms=timings,
        )
