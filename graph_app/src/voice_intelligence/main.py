from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from voice_intelligence import __version__
from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.cache import CacheMetrics, HIRACacheManager
from voice_intelligence.config import Settings, get_settings
from voice_intelligence.llm import ConfigurableLLMClient, LLMError
from voice_intelligence.logging_utils import StageTimer, configure_logging, get_logger
from voice_intelligence.qa import Citation, GroundedAnswer
from voice_intelligence.store import HIRAChromaStore
from voice_intelligence.translate import (
    SarvamTranslator,
    detect_language_code,
    normalize_language_code,
)
from voice_intelligence.validation import (
    validate_audio_upload,
    validate_image_upload,
    validate_question_input,
)
from voice_intelligence.vision import ImageVectorAnalyzer, ImageVectorContext
from voice_intelligence.voice import SarvamAPIError, SarvamVoiceClient, VoiceLoopResult

STATIC_DIR = Path(__file__).parent / "static"


class QARequest(BaseModel):
    question: str = Field(default="")
    language_code: str | None = Field(default=None)
    include_audio: bool = Field(default=False)
    image_base64: str | None = Field(default=None)
    image_filename: str | None = Field(default=None)


class VoiceQAResult(BaseModel):
    transcript_en: str
    detected_language_code: str
    found: bool
    answer_en: str
    translated_answer: str = Field(default="")
    protected_terms: list[str] = Field(default_factory=list)
    image_context: dict[str, Any] | None = Field(default=None)
    citations: list[Citation] = Field(default_factory=list)
    agent_path: str
    verified: bool
    verification_reason: str
    cache_status: str = Field(default="miss")
    cache_layer: str = Field(default="none")
    cache_similarity: float = Field(default=0.0)
    tokens_saved: int = Field(default=0)
    audio_base64: str
    timings_ms: dict[str, float] = Field(default_factory=dict)


def get_voice_client(cfg: Settings = Depends(get_settings)) -> SarvamVoiceClient:
    mock_mode = cfg.llm_provider == "mock" and not cfg.has_sarvam_key()
    return SarvamVoiceClient(settings=cfg, mock_mode=mock_mode)


def get_translator(cfg: Settings = Depends(get_settings)) -> SarvamTranslator:
    mock_mode = cfg.llm_provider == "mock" and not cfg.has_sarvam_key()
    return SarvamTranslator(settings=cfg, mock_mode=mock_mode)


def get_orchestrator(cfg: Settings = Depends(get_settings)) -> HIRAOrchestrator:
    """Bootstrap graph_app QA: Neo4j high-level retrieval; no Chroma ingest.

    An empty in-memory Chroma store is kept only so optional image analysis
    can no-op safely without blocking voice/text QA.
    """
    # Fail loud if graph stack is missing critical env (same keys as ingest).
    import sys
    from pathlib import Path

    _graph_app = Path(__file__).resolve().parents[2]
    if str(_graph_app) not in sys.path:
        sys.path.insert(0, str(_graph_app))
    from ingest.config import load_settings as load_ingest_settings

    ingest_settings = load_ingest_settings()
    if not ingest_settings.neo4j_uri:
        raise RuntimeError("NEO4J_URI required for graph_app orchestrator")
    if not (ingest_settings.openrouter_api_key or "").strip():
        raise RuntimeError("OPENROUTER_API_KEY required for graph_app retrieval")

    store = HIRAChromaStore(
        persist_dir=cfg.chroma_persist_dir,
        collection_name=cfg.chroma_collection_name,
        in_memory=True,
    )
    llm_client = ConfigurableLLMClient(settings=cfg)
    return HIRAOrchestrator(
        store=store,
        llm_client=llm_client,
        hlr_top_k=cfg.hlr_top_k,
        hlr_threshold=cfg.hlr_threshold,
        hlr_provider=cfg.hlr_provider,
    )


def _decode_base64_image(raw_b64: str) -> bytes:
    cleaned = raw_b64.strip()
    if "," in cleaned and cleaned.lower().startswith("data:image"):
        cleaned = cleaned.split(",", 1)[1]
    try:
        return base64.b64decode(cleaned)
    except Exception as exc:
        raise ValueError(f"Invalid base64 image payload: {exc}") from exc


def create_app(
    settings: Settings | None = None,
    voice_client: SarvamVoiceClient | None = None,
    orchestrator: HIRAOrchestrator | None = None,
    translator: SarvamTranslator | None = None,
    cache_manager: HIRACacheManager | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    logger = get_logger("app")

    shared_cache = cache_manager or HIRACacheManager(
        cache_dir=resolved_settings.cache_dir,
        data_dir=resolved_settings.hira_data_dir,
        enabled=resolved_settings.cache_enabled,
        hit_threshold=resolved_settings.cache_hit_threshold,
        safety_threshold=resolved_settings.cache_safety_threshold,
        ttl_hours=resolved_settings.cache_ttl_hours,
        persist=(settings is None),
    )

    if orchestrator is not None and orchestrator.cache_manager is None and cache_manager is not None:
        orchestrator.cache_manager = shared_cache

    app = FastAPI(
        title="Plant Voice Intelligence",
        description="Voice-first HIRA/SOP safety assistant for manufacturing plant workers",
        version=__version__,
    )

    def _default_orchestrator_with_cache(cfg: Settings = Depends(get_settings)) -> HIRAOrchestrator:
        orch = get_orchestrator(cfg)
        orch.cache_manager = shared_cache
        return orch

    app.dependency_overrides[get_orchestrator] = _default_orchestrator_with_cache

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: resolved_settings
    if voice_client is not None:
        app.dependency_overrides[get_voice_client] = lambda: voice_client
    if orchestrator is not None:
        app.dependency_overrides[get_orchestrator] = lambda: orchestrator
    if translator is not None:
        app.dependency_overrides[get_translator] = lambda: translator

    @app.get("/metrics/cache", response_model=CacheMetrics, tags=["system", "cache"])
    def cache_metrics_endpoint() -> CacheMetrics:
        return shared_cache.get_metrics()

    @app.get("/", response_class=HTMLResponse, tags=["frontend"])
    def serve_frontend() -> HTMLResponse:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend index.html not found.")
        return HTMLResponse(content=index_path.read_text(encoding="utf-8"))

    @app.get("/health", tags=["system"])
    def health_check(cfg: Settings = Depends(get_settings)) -> dict[str, object]:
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
            "openai_key_configured": cfg.has_openai_key(),
            "chroma_collection": cfg.chroma_collection_name,
        }

    @app.post("/voice/echo", response_model=VoiceLoopResult, tags=["voice"])
    async def voice_echo_loop(
        file: UploadFile = File(...),
        client: SarvamVoiceClient = Depends(get_voice_client),
    ) -> VoiceLoopResult:
        audio_bytes = await file.read()
        try:
            validate_audio_upload(
                audio_bytes=audio_bytes,
                filename=file.filename,
                content_type=file.content_type,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        try:
            return client.run_echo_voice_loop(
                audio_bytes=audio_bytes,
                filename=file.filename or "input.wav",
                content_type=file.content_type or "audio/wav",
            )
        except SarvamAPIError as exc:
            logger.error("Voice echo loop failed: %s", exc)
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/qa/ask", response_model=GroundedAnswer, tags=["qa"])
    def ask_grounded_qa(
        request: QARequest,
        agent_orchestrator: HIRAOrchestrator = Depends(get_orchestrator),
        tr_client: SarvamTranslator = Depends(get_translator),
        v_client: SarvamVoiceClient = Depends(get_voice_client),
    ) -> GroundedAnswer:
        img_ctx: ImageVectorContext | None = None
        image_timings: dict[str, float] = {}

        if request.image_base64 and request.image_base64.strip():
            try:
                img_bytes = _decode_base64_image(request.image_base64)
                validate_image_upload(img_bytes, filename=request.image_filename)
                analyzer = ImageVectorAnalyzer(store=agent_orchestrator.store)
                with StageTimer("image_vectorize", timings=image_timings):
                    img_ctx = analyzer.analyze_image(img_bytes, filename=request.image_filename)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        raw_question = request.question.strip()
        if not raw_question and img_ctx is not None:
            matched_doc = img_ctx.matched_doc_ids[0] if img_ctx.matched_doc_ids else "QSHE-H-C&I-G-01"
            raw_question = (
                f"What are the hazards, existing safety controls, and requirements in {matched_doc} "
                f"for {img_ctx.visual_archetype}?"
            )

        try:
            question, validated_lang = validate_question_input(
                question=raw_question,
                language_code=request.language_code,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        target_lang = detect_language_code(
            question,
            preferred_language_code=validated_lang,
        )

        try:
            answer = agent_orchestrator.answer_question(question, image_context=img_ctx)
            answer.timings_ms.update(image_timings)
            with StageTimer("translate_back", timings=answer.timings_ms):
                tr_res = tr_client.translate_answer(
                    text_en=answer.answer_en,
                    target_language_code=target_lang,
                )
            answer.detected_language_code = target_lang
            answer.translated_answer = tr_res.translated_text
            answer.protected_terms = tr_res.protected_terms

            if request.include_audio:
                with StageTimer("tts", timings=answer.timings_ms):
                    tts_res = v_client.text_to_speech(
                        text=answer.translated_answer,
                        language_code=target_lang,
                    )
                answer.audio_base64 = tts_res.audio_base64

            return answer
        except (LLMError, SarvamAPIError) as exc:
            logger.error("Grounded Q&A failed: %s", exc)
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except Exception as exc:
            # Neo4j down / unreachable → clear 503 instead of opaque 500
            name = type(exc).__name__
            msg = str(exc)
            if "ServiceUnavailable" in name or "Unable to retrieve routing" in msg or "7687" in msg:
                logger.error("Neo4j unavailable during Q&A: %s", exc)
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Neo4j is not reachable on NEO4J_URI. "
                        "Start DBMS VoiceIntelligence-1 (run: powershell -File graph_app/start_neo4j.ps1) "
                        "or start it from Neo4j Desktop 2, then retry."
                    ),
                ) from exc
            raise

    @app.post("/voice/ask", response_model=VoiceQAResult, tags=["voice", "qa"])
    async def voice_grounded_qa(
        file: UploadFile = File(...),
        image: UploadFile | None = File(default=None),
        language_code: str | None = Form(default=None),
        client: SarvamVoiceClient = Depends(get_voice_client),
        agent_orchestrator: HIRAOrchestrator = Depends(get_orchestrator),
        tr_client: SarvamTranslator = Depends(get_translator),
    ) -> VoiceQAResult:
        audio_bytes = await file.read()
        try:
            validate_audio_upload(
                audio_bytes=audio_bytes,
                filename=file.filename,
                content_type=file.content_type,
                language_code=language_code,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        timings: dict[str, float] = {}
        img_ctx: ImageVectorContext | None = None

        if image is not None and image.filename:
            img_bytes = await image.read()
            if img_bytes:
                try:
                    validate_image_upload(
                        image_bytes=img_bytes,
                        filename=image.filename,
                        content_type=image.content_type,
                    )
                    analyzer = ImageVectorAnalyzer(store=agent_orchestrator.store)
                    with StageTimer("image_vectorize", timings=timings):
                        img_ctx = analyzer.analyze_image(img_bytes, filename=image.filename)
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc

        try:
            with StageTimer("stt_translate", timings=timings):
                stt_res = client.speech_to_english(
                    audio_bytes=audio_bytes,
                    filename=file.filename or "input.wav",
                    content_type=file.content_type or "audio/wav",
                    language_code=language_code,
                )

            target_lang = normalize_language_code(
                language_code or stt_res.detected_language_code
            )

            qa_res = agent_orchestrator.answer_question(
                stt_res.transcript,
                image_context=img_ctx,
            )
            timings.update(qa_res.timings_ms)

            with StageTimer("translate_back", timings=timings):
                tr_res = tr_client.translate_answer(
                    text_en=qa_res.answer_en,
                    target_language_code=target_lang,
                )

            with StageTimer("tts", timings=timings):
                tts_res = client.text_to_speech(
                    text=tr_res.translated_text,
                    language_code=target_lang,
                )

            return VoiceQAResult(
                transcript_en=stt_res.transcript,
                detected_language_code=target_lang,
                found=qa_res.found,
                answer_en=qa_res.answer_en,
                translated_answer=tr_res.translated_text,
                protected_terms=tr_res.protected_terms,
                image_context=qa_res.image_context,
                citations=qa_res.citations,
                agent_path=qa_res.agent_path,
                verified=qa_res.verified,
                verification_reason=qa_res.verification_reason,
                cache_status=qa_res.cache_status,
                cache_layer=qa_res.cache_layer,
                cache_similarity=qa_res.cache_similarity,
                tokens_saved=qa_res.tokens_saved,
                audio_base64=tts_res.audio_base64,
                timings_ms=timings,
            )
        except (SarvamAPIError, LLMError) as exc:
            logger.error("Voice grounded Q&A failed: %s", exc)
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except Exception as exc:
            name = type(exc).__name__
            msg = str(exc)
            if "ServiceUnavailable" in name or "Unable to retrieve routing" in msg or "7687" in msg:
                logger.error("Neo4j unavailable during voice Q&A: %s", exc)
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Neo4j is not reachable on NEO4J_URI. "
                        "Start DBMS VoiceIntelligence-1 (run: powershell -File graph_app/start_neo4j.ps1) "
                        "or start it from Neo4j Desktop 2, then retry."
                    ),
                ) from exc
            raise

    return app


app = create_app()
