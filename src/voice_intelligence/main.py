from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from voice_intelligence import __version__
from voice_intelligence.agents import HIRAOrchestrator
from voice_intelligence.config import Settings, get_settings
from voice_intelligence.ingest import ingest_hiras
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
    validate_question_input,
)
from voice_intelligence.voice import SarvamAPIError, SarvamVoiceClient, VoiceLoopResult

STATIC_DIR = Path(__file__).parent / "static"


class QARequest(BaseModel):
    question: str = Field(min_length=1)
    language_code: str | None = Field(default=None)
    include_audio: bool = Field(default=False)


class VoiceQAResult(BaseModel):
    transcript_en: str
    detected_language_code: str
    found: bool
    answer_en: str
    translated_answer: str = Field(default="")
    protected_terms: list[str] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    agent_path: str
    verified: bool
    verification_reason: str
    audio_base64: str
    timings_ms: dict[str, float] = Field(default_factory=dict)


def get_voice_client(cfg: Settings = Depends(get_settings)) -> SarvamVoiceClient:
    mock_mode = cfg.llm_provider == "mock" and not cfg.has_sarvam_key()
    return SarvamVoiceClient(settings=cfg, mock_mode=mock_mode)


def get_translator(cfg: Settings = Depends(get_settings)) -> SarvamTranslator:
    mock_mode = cfg.llm_provider == "mock" and not cfg.has_sarvam_key()
    return SarvamTranslator(settings=cfg, mock_mode=mock_mode)


def get_orchestrator(cfg: Settings = Depends(get_settings)) -> HIRAOrchestrator:
    store = HIRAChromaStore(
        persist_dir=cfg.chroma_persist_dir,
        collection_name=cfg.chroma_collection_name,
    )
    if store.count() == 0 and cfg.hira_data_dir.exists():
        ingest_hiras(data_dir=cfg.hira_data_dir, store=store)
    llm_client = ConfigurableLLMClient(settings=cfg)
    return HIRAOrchestrator(store=store, llm_client=llm_client)


def create_app(
    settings: Settings | None = None,
    voice_client: SarvamVoiceClient | None = None,
    orchestrator: HIRAOrchestrator | None = None,
    translator: SarvamTranslator | None = None,
) -> FastAPI:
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
    if orchestrator is not None:
        app.dependency_overrides[get_orchestrator] = lambda: orchestrator
    if translator is not None:
        app.dependency_overrides[get_translator] = lambda: translator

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
        try:
            question, validated_lang = validate_question_input(
                question=request.question,
                language_code=request.language_code,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        target_lang = detect_language_code(
            question,
            preferred_language_code=validated_lang,
        )

        try:
            answer = agent_orchestrator.answer_question(question)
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

    @app.post("/voice/ask", response_model=VoiceQAResult, tags=["voice", "qa"])
    async def voice_grounded_qa(
        file: UploadFile = File(...),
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

            qa_res = agent_orchestrator.answer_question(stt_res.transcript)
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
                citations=qa_res.citations,
                agent_path=qa_res.agent_path,
                verified=qa_res.verified,
                verification_reason=qa_res.verification_reason,
                audio_base64=tts_res.audio_base64,
                timings_ms=timings,
            )
        except (SarvamAPIError, LLMError) as exc:
            logger.error("Voice grounded Q&A failed: %s", exc)
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    return app


app = create_app()
