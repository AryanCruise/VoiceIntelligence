"""FastAPI application entry point for Plant Voice Intelligence."""

from __future__ import annotations

from fastapi import Depends, FastAPI

from voice_intelligence import __version__
from voice_intelligence.config import Settings, get_settings
from voice_intelligence.logging_utils import configure_logging, get_logger


def create_app(settings: Settings | None = None) -> FastAPI:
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

    return app


app = create_app()
