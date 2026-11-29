"""Centralized environment configuration using pydantic-settings.

All secrets are loaded strictly from environment variables or a local .env file.
Supports free-tier and local open-source providers (Gemini Free Tier, Groq Free Tier,
local Ollama, or offline Mock) behind a single configuration interface.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProviderType = Literal["gemini", "groq", "ollama", "mock"]
LogLevelType = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application & Server
    app_env: str = Field(default="development", description="Runtime environment name")
    app_host: str = Field(default="127.0.0.1", description="Bind host for FastAPI server")
    app_port: int = Field(default=8000, ge=1, le=65535, description="Bind port for FastAPI server")
    log_level: LogLevelType = Field(default="INFO", description="Root logging level")

    # Sarvam AI Voice & Translation Stack
    sarvam_api_key: str = Field(default="", description="Sarvam AI subscription key")
    sarvam_base_url: str = Field(
        default="https://api.sarvam.ai",
        description="Base URL for Sarvam AI REST APIs",
    )
    sarvam_stt_model: str = Field(
        default="saaras:v3",
        description="Sarvam speech-to-text / speech-to-English translate model",
    )
    sarvam_translate_model: str = Field(
        default="mayura:v1",
        description="Sarvam text translation model",
    )
    sarvam_tts_model: str = Field(
        default="bulbul:v2",
        description="Sarvam Bulbul text-to-speech model",
    )
    sarvam_tts_speaker: str = Field(
        default="anushka",
        description="Default Sarvam Bulbul voice speaker",
    )

    # Configurable LLM Provider (Free-tier friendly)
    llm_provider: LLMProviderType = Field(
        default="gemini",
        description="Active LLM backend: gemini, groq, ollama, or mock",
    )

    # Google Gemini Free Tier
    gemini_api_key: str = Field(default="", description="Google AI Studio API key")
    gemini_fast_model: str = Field(default="gemini-2.5-flash", description="Fast/Talker Gemini model")
    gemini_reasoner_model: str = Field(
        default="gemini-2.5-flash",
        description="Reasoner/Verifier Gemini model",
    )

    # Groq Cloud Free Tier
    groq_api_key: str = Field(default="", description="Groq Cloud free-tier API key")
    groq_fast_model: str = Field(
        default="llama-3.1-8b-instant",
        description="Fast/Talker Groq model",
    )
    groq_reasoner_model: str = Field(
        default="llama-3.3-70b-versatile",
        description="Reasoner/Verifier Groq model",
    )

    # Local Ollama (Zero API cost)
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Local Ollama server URL",
    )
    ollama_fast_model: str = Field(default="qwen2.5:3b", description="Fast local Ollama model")
    ollama_reasoner_model: str = Field(
        default="qwen2.5:7b",
        description="Reasoner local Ollama model",
    )

    # Local Chroma Vector Store & HIRA Data Paths
    chroma_persist_dir: Path = Field(
        default=Path(".chroma"),
        description="Local directory for ChromaDB persistence",
    )
    chroma_collection_name: str = Field(
        default="hira_knowledge",
        description="ChromaDB collection name for HIRA/SOP chunks",
    )
    hira_data_dir: Path = Field(
        default=Path("The 36 HIRAs"),
        description="Root directory containing the 36 HIRA documents and extracted context packs",
    )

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
        """Return the configured fast/talker model for the selected LLM provider."""
        if self.llm_provider == "gemini":
            return self.gemini_fast_model
        if self.llm_provider == "groq":
            return self.groq_fast_model
        if self.llm_provider == "ollama":
            return self.ollama_fast_model
        return "mock-fast"

    @property
    def active_reasoner_model(self) -> str:
        """Return the configured reasoner model for the selected LLM provider."""
        if self.llm_provider == "gemini":
            return self.gemini_reasoner_model
        if self.llm_provider == "groq":
            return self.groq_reasoner_model
        if self.llm_provider == "ollama":
            return self.ollama_reasoner_model
        return "mock-reasoner"

    def has_sarvam_key(self) -> bool:
        """Check whether a non-placeholder Sarvam API key is configured."""
        key = self.sarvam_api_key.strip()
        return bool(key and key != "your_sarvam_api_key_here")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
