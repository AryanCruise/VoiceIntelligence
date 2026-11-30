from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProviderType = Literal["sarvam", "openai", "gemini", "groq", "ollama", "mock"]
LogLevelType = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = Field(default="development")
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000, ge=1, le=65535)
    log_level: LogLevelType = Field(default="INFO")

    sarvam_api_key: str = Field(default="")
    sarvam_base_url: str = Field(default="https://api.sarvam.ai")
    sarvam_stt_model: str = Field(default="saaras:v3")
    sarvam_translate_model: str = Field(default="mayura:v1")
    sarvam_tts_model: str = Field(default="bulbul:v3")
    sarvam_tts_speaker: str = Field(default="shubh")
    sarvam_chat_model: str = Field(default="sarvam-105b-conversations")

    llm_provider: LLMProviderType = Field(default="sarvam")

    openai_api_key: str = Field(default="")
    openai_base_url: str = Field(default="https://api.openai.com/v1")
    openai_fast_model: str = Field(default="gpt-4o-mini")
    openai_reasoner_model: str = Field(default="gpt-4o-mini")

    gemini_api_key: str = Field(default="")
    gemini_fast_model: str = Field(default="gemini-2.5-flash")
    gemini_reasoner_model: str = Field(default="gemini-2.5-flash")

    groq_api_key: str = Field(default="")
    groq_fast_model: str = Field(default="llama-3.1-8b-instant")
    groq_reasoner_model: str = Field(default="llama-3.3-70b-versatile")

    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_fast_model: str = Field(default="qwen2.5:3b")
    ollama_reasoner_model: str = Field(default="qwen2.5:7b")

    chroma_persist_dir: Path = Field(default=Path(".chroma"))
    chroma_collection_name: str = Field(default="hira_knowledge")
    hira_data_dir: Path = Field(default=Path("The 36 HIRAs"))

    hlr_top_k: int = Field(default=5, ge=1, le=20)
    hlr_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    hlr_provider: str = Field(default="openrouter")

    cache_enabled: bool = Field(default=True)
    cache_hit_threshold: float = Field(default=0.92, ge=0.0, le=1.0)
    cache_safety_threshold: str = Field(default="0.95")
    cache_ttl_hours: float = Field(default=24.0, gt=0.0)
    cache_dir: Path = Field(default=Path(".cache"))

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_llm_provider(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @property
    def active_fast_model(self) -> str:
        if self.llm_provider == "sarvam":
            return self.sarvam_chat_model
        if self.llm_provider == "openai":
            return self.openai_fast_model
        if self.llm_provider == "gemini":
            return self.gemini_fast_model
        if self.llm_provider == "groq":
            return self.groq_fast_model
        if self.llm_provider == "ollama":
            return self.ollama_fast_model
        return "mock-fast"

    @property
    def active_reasoner_model(self) -> str:
        if self.llm_provider == "sarvam":
            return self.sarvam_chat_model
        if self.llm_provider == "openai":
            return self.openai_reasoner_model
        if self.llm_provider == "gemini":
            return self.gemini_reasoner_model
        if self.llm_provider == "groq":
            return self.groq_reasoner_model
        if self.llm_provider == "ollama":
            return self.ollama_reasoner_model
        return "mock-reasoner"

    def has_sarvam_key(self) -> bool:
        key = self.sarvam_api_key.strip()
        return bool(key and key != "your_sarvam_api_key_here")

    def has_openai_key(self) -> bool:
        key = self.openai_api_key.strip()
        return bool(key and key != "your_openai_api_key_here")

    def has_gemini_key(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key and key != "your_gemini_api_key_here")

    def has_groq_key(self) -> bool:
        key = self.groq_api_key.strip()
        return bool(key and key != "your_groq_api_key_here")

    def has_active_llm_key(self) -> bool:
        if self.llm_provider == "sarvam":
            return self.has_sarvam_key()
        if self.llm_provider == "openai":
            return self.has_openai_key()
        if self.llm_provider == "gemini":
            return self.has_gemini_key()
        if self.llm_provider == "groq":
            return self.has_groq_key()
        return True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
