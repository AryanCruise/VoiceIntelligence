from pathlib import Path

import pytest
from pydantic import ValidationError

from voice_intelligence.config import Settings, get_settings


def test_default_settings_load_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("SARVAM_STT_MODEL", raising=False)
    settings = Settings(_env_file=None)

    assert settings.sarvam_stt_model == "saaras:v3"
    assert settings.sarvam_tts_model == "bulbul:v3"
    assert settings.sarvam_tts_speaker == "shubh"
    assert settings.sarvam_translate_model == "mayura:v1"
    assert settings.llm_provider == "sarvam"
    assert settings.active_fast_model == "sarvam-105b-conversations"
    assert settings.chroma_collection_name == "hira_knowledge"
    assert settings.hira_data_dir == Path("The 36 HIRAs")


def test_provider_model_resolution() -> None:
    sarvam_settings = Settings(_env_file=None, llm_provider="SARVAM")
    assert sarvam_settings.llm_provider == "sarvam"
    assert sarvam_settings.active_fast_model == "sarvam-105b-conversations"
    assert sarvam_settings.active_reasoner_model == "sarvam-105b-conversations"

    openai_settings = Settings(_env_file=None, llm_provider="OPENAI")
    assert openai_settings.llm_provider == "openai"
    assert openai_settings.active_fast_model == "gpt-4o-mini"
    assert openai_settings.active_reasoner_model == "gpt-4o-mini"

    groq_settings = Settings(_env_file=None, llm_provider="GROQ")
    assert groq_settings.llm_provider == "groq"
    assert groq_settings.active_fast_model == "llama-3.1-8b-instant"
    assert groq_settings.active_reasoner_model == "llama-3.3-70b-versatile"

    ollama_settings = Settings(_env_file=None, llm_provider="ollama")
    assert ollama_settings.active_fast_model == "qwen2.5:3b"
    assert ollama_settings.active_reasoner_model == "qwen2.5:7b"

    mock_settings = Settings(_env_file=None, llm_provider="mock")
    assert mock_settings.active_fast_model == "mock-fast"
    assert mock_settings.active_reasoner_model == "mock-reasoner"


def test_sarvam_and_openai_key_placeholder_detection() -> None:
    assert not Settings(_env_file=None, sarvam_api_key="").has_sarvam_key()
    assert not Settings(_env_file=None, sarvam_api_key="your_sarvam_api_key_here").has_sarvam_key()
    assert Settings(_env_file=None, sarvam_api_key="sk_live_valid_test").has_sarvam_key()

    assert not Settings(_env_file=None, openai_api_key="").has_openai_key()
    assert not Settings(_env_file=None, openai_api_key="your_openai_api_key_here").has_openai_key()
    assert Settings(_env_file=None, openai_api_key="sk-proj-valid-key").has_openai_key()


def test_invalid_provider_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="unsupported_provider")


def test_get_settings_returns_settings_instance() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    assert isinstance(settings, Settings)
