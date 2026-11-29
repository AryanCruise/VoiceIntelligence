"""FastAPI application entry point for Plant Voice Intelligence."""

from __future__ import annotations

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile

from voice_intelligence import __version__
from voice_intelligence.config import Settings, get_settings
from voice_intelligence.logging_utils import configure_logging, get_logger
from voice_intelligence.voice import SarvamAPIError, SarvamVoiceClient, VoiceLoopResult


def get_voice_client(cfg: Settings = Depends(get_settings)) -> SarvamVoiceClient:
    """Dependency provider for SarvamVoiceClient."""
    mock_mode = cfg.llm_provider == "mock" and not cfg.has_sarvam_key()
    return SarvamVoiceClient(settings=cfg, mock_mode=mock_mode)


def create_app(
    settings: Settings | None = None,
    voice_client: SarvamVoiceClient | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    logger = get_logger("app")

    app = FastAPI(
        title="Plant Voice Intelligence",
        description="Voice-first HIRA/SOP safety assistant for manufacturing plant workers",
        version=__version__,
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: resolved_settings
    if voice_client is not None:
        app.dependency_overrides[get_voice_client] = lambda: voice_client

    @app.get("/health", tags=["system"])
    def health_check(cfg: Settings = Depends(get_settings)) -> dict[str, object]:
        """Return service health and active configuration summary (no secrets exposed)."""
        logger.debug("Health check requested")
        return {
            "status": "ok",
            "version": __version__,
            "environment": cfg.app_env,
            "llm_provider": cfg.llm_provider,
            "fast_model": cfg.active_fast_model,
            "reasoner_model": cfg.active_reasoner_model,
            "sarvam_stt_model": cfg.sarvam_stt_model,
            "sarvam_tts_model": cfg.sarvam_tts_model,
            "sarvam_translate_model": cfg.sarvam_translate_model,
            "sarvam_key_configured": cfg.has_sarvam_key(),
            "chroma_collection": cfg.chroma_collection_name,
        }

    @app.post("/voice/echo", response_model=VoiceLoopResult, tags=["voice"])
    async def voice_echo_loop(
        file: UploadFile = File(..., description="Spoken audio file (WAV, MP3, WebM, OGG)"),
        client: SarvamVoiceClient = Depends(get_voice_client),
    ) -> VoiceLoopResult:
        """Phase 1 voice loop: audio in -> English text -> echo reply -> TTS audio out."""
        audio_bytes = await file.read()
        if not audio_bytes:
            raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")

        try:
            return client.run_echo_voice_loop(
                audio_bytes=audio_bytes,
                filename=file.filename or "input.wav",
                content_type=file.content_type or "audio/wav",
            )
        except SarvamAPIError as exc:
            logger.error("Voice echo loop failed: %s", exc)
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    return app


app = create_app()
