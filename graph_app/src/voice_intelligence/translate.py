from __future__ import annotations

import re
from typing import Any

import httpx
from pydantic import BaseModel, Field

from voice_intelligence.config import Settings, get_settings
from voice_intelligence.logging_utils import get_logger
from voice_intelligence.resilience import request_with_retry
from voice_intelligence.voice import SarvamAPIError

logger = get_logger("translate")

SUPPORTED_INDIC_LANGUAGES = frozenset(
    {
        "en-IN",
        "hi-IN",
        "mr-IN",
        "ta-IN",
        "te-IN",
        "kn-IN",
        "ml-IN",
        "bn-IN",
        "gu-IN",
        "pa-IN",
        "od-IN",
    }
)

PROTECTED_PLANT_GLOSSARY: tuple[str, ...] = (
    "Factories Act 1948",
    "Time Weighted Average",
    "Differential Pressure Transmitter",
    "Pressure Transmitter",
    "Control Valve",
    "Impulse Line",
    "Impulse Lines",
    "Root Valve",
    "Root Valves",
    "Isolation Valve",
    "Isolation Valves",
    "Thermocouple",
    "Portable Monitor",
    "Coke Oven Gas",
    "Blast Furnace Gas",
    "Converter Gas",
    "Mixed Gas",
    "Analyzer",
    "TWA",
    "CO",
    "COG",
    "BFG",
    "LDG",
    "PPEs",
    "PPE",
    "MSDS",
    "PTW",
    "LOTO",
    "SCBA",
    "PLC",
    "DCS",
    "UPS",
    "RTD",
)

_PROTECTED_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bQSHE-[A-Z0-9&-]+\b", re.IGNORECASE),
    re.compile(r"\bSG-\d+\b", re.IGNORECASE),
    re.compile(r"\bRAL\s*-\s*\d+\b", re.IGNORECASE),
    re.compile(r"\bSection\s+\d+(?:\.\d+)?\b", re.IGNORECASE),
    re.compile(r"\bHazard\s+\d+\b", re.IGNORECASE),
    re.compile(
        r"\b\d+(?:\.\d+)?\s*(?:ppm|minutes|minute|mins|min|hours|hour|hrs|hr|bar|nm|°c|deg\s*c|kv|ma|hz|db|dba|%)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:" + "|".join(re.escape(term) for term in PROTECTED_PLANT_GLOSSARY) + r")\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b\d+(?:\.\d+)?\b"),
)

_MARATHI_DEVANAGARI_MARKERS = frozenset({"आहे", "काय", "कसे", "किती", "साठी", "मध्ये", "आणि", "नाही"})
_HINDI_ROMAN_MARKERS = frozenset({"kya", "hai", "kitna", "kaise", "chahiye", "mein", "aur", "nahi", "karna"})
_MARATHI_ROMAN_MARKERS = frozenset({"aahe", "ahe", "kay", "kasa", "kiti", "madhe", "sathi"})
_TAMIL_ROMAN_MARKERS = frozenset({"enna", "eppadi", "evvalavu", "irukku", "vendam"})


class GlossaryProtectionResult(BaseModel):
    masked_text: str
    placeholders: dict[str, str] = Field(default_factory=dict)
    protected_terms: list[str] = Field(default_factory=list)


class TranslationResult(BaseModel):
    source_text: str
    translated_text: str
    source_language_code: str = Field(default="en-IN")
    target_language_code: str
    protected_terms: list[str] = Field(default_factory=list)
    request_id: str | None = Field(default=None)


def normalize_language_code(language_code: str | None) -> str:
    if not language_code:
        return "en-IN"
    cleaned = language_code.strip()
    for code in SUPPORTED_INDIC_LANGUAGES:
        if code.lower() == cleaned.lower():
            return code
    short_map = {
        "en": "en-IN",
        "hi": "hi-IN",
        "mr": "mr-IN",
        "ta": "ta-IN",
        "te": "te-IN",
        "kn": "kn-IN",
        "ml": "ml-IN",
        "bn": "bn-IN",
        "gu": "gu-IN",
        "pa": "pa-IN",
        "od": "od-IN",
        "or": "od-IN",
    }
    prefix = cleaned.split("-")[0].lower()
    return short_map.get(prefix, "en-IN")


def detect_language_code(text: str, preferred_language_code: str | None = None) -> str:
    if preferred_language_code and preferred_language_code.strip():
        norm = normalize_language_code(preferred_language_code)
        if norm != "en-IN" or preferred_language_code.strip().lower().startswith("en"):
            return norm

    for ch in text:
        cp = ord(ch)
        if 0x0B80 <= cp <= 0x0BFF:
            return "ta-IN"
        if 0x0C00 <= cp <= 0x0C7F:
            return "te-IN"
        if 0x0C80 <= cp <= 0x0CFF:
            return "kn-IN"
        if 0x0D00 <= cp <= 0x0D7F:
            return "ml-IN"
        if 0x0980 <= cp <= 0x09FF:
            return "bn-IN"
        if 0x0A80 <= cp <= 0x0AFF:
            return "gu-IN"
        if 0x0A00 <= cp <= 0x0A7F:
            return "pa-IN"
        if 0x0B00 <= cp <= 0x0B7F:
            return "od-IN"

    if any(0x0900 <= ord(ch) <= 0x097F for ch in text):
        words = set(text.split())
        if words & _MARATHI_DEVANAGARI_MARKERS or "ळ" in text:
            return "mr-IN"
        return "hi-IN"

    roman_words = set(re.findall(r"[a-z]+", text.lower()))
    if len(roman_words & _MARATHI_ROMAN_MARKERS) >= 1:
        return "mr-IN"
    if len(roman_words & _TAMIL_ROMAN_MARKERS) >= 1:
        return "ta-IN"
    if len(roman_words & _HINDI_ROMAN_MARKERS) >= 1:
        return "hi-IN"

    return "en-IN"


def protect_glossary_terms(text: str) -> GlossaryProtectionResult:
    placeholders: dict[str, str] = {}
    protected_terms: list[str] = []
    counter = 0

    def replacer(match: re.Match[str]) -> str:
        nonlocal counter
        token = match.group(0)
        key = f"GLOSS_{counter}_END"
        counter += 1
        placeholders[key] = token
        protected_terms.append(token)
        return key

    masked = text
    for pattern in _PROTECTED_PATTERNS:
        def safe_replace(m: re.Match[str]) -> str:
            span_text = m.group(0)
            if "GLOSS_" in span_text:
                return span_text
            return replacer(m)

        masked = pattern.sub(safe_replace, masked)

    return GlossaryProtectionResult(
        masked_text=masked,
        placeholders=placeholders,
        protected_terms=protected_terms,
    )


def restore_glossary_terms(translated_text: str, protection: GlossaryProtectionResult) -> str:
    restored = translated_text
    for key in sorted(protection.placeholders.keys(), key=len, reverse=True):
        original = protection.placeholders[key]
        pattern = re.compile(re.escape(key), re.IGNORECASE)
        if pattern.search(restored):
            restored = pattern.sub(lambda _, orig=original: orig, restored)
        else:
            idx_num = key.replace("GLOSS_", "").replace("_END", "")
            fallback_pattern = re.compile(rf"GLOSS\s*[_-]?\s*{re.escape(idx_num)}\s*(?:[_-]?\s*END)?", re.IGNORECASE)
            if fallback_pattern.search(restored):
                restored = fallback_pattern.sub(lambda _, orig=original: orig, restored)
            elif original not in restored:
                restored = f"{restored} ({original})"
    return restored.strip()


class SarvamTranslator:
    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.Client | None = None,
        mock_mode: bool = False,
    ) -> None:
        self.settings = settings or get_settings()
        self._http_client = http_client
        self.mock_mode = mock_mode

    def translate_query_to_english(
        self,
        text_indic: str,
        source_language_code: str = "auto",
    ) -> str:
        cleaned = text_indic.strip()
        if not cleaned or all(ord(ch) < 128 for ch in cleaned):
            return cleaned
        if self.mock_mode or not self.settings.has_sarvam_key():
            return cleaned

        url = f"{self.settings.sarvam_base_url.rstrip('/')}/translate"
        headers = {
            "api-subscription-key": self.settings.sarvam_api_key,
            "Content-Type": "application/json",
        }
        norm_src = "auto" if source_language_code == "auto" else normalize_language_code(source_language_code)
        payload: dict[str, Any] = {
            "input": cleaned,
            "source_language_code": norm_src,
            "target_language_code": "en-IN",
            "model": self.settings.sarvam_translate_model,
            "numerals_format": "international",
        }
        try:
            if self._http_client is not None:
                response = request_with_retry(self._http_client, "POST", url, headers=headers, json=payload)
            else:
                with httpx.Client(timeout=30.0) as client:
                    response = request_with_retry(client, "POST", url, headers=headers, json=payload)
            if response.status_code == 200:
                tr_text = str(response.json().get("translated_text") or "").strip()
                if tr_text:
                    return tr_text
        except Exception as exc:
            logger.warning("Query-to-English pre-translation skipped: %s", exc)
        return cleaned

    def translate_answer(
        self,
        text_en: str,
        target_language_code: str,
    ) -> TranslationResult:
        cleaned = text_en.strip()
        if not cleaned:
            raise ValueError("text_en cannot be empty")

        norm_target = normalize_language_code(target_language_code)
        protection = protect_glossary_terms(cleaned)

        if norm_target == "en-IN":
            return TranslationResult(
                source_text=cleaned,
                translated_text=cleaned,
                source_language_code="en-IN",
                target_language_code="en-IN",
                protected_terms=protection.protected_terms,
                request_id="passthrough-en",
            )

        if self.mock_mode:
            mock_prefix = {
                "hi-IN": "हिंदी अनुवाद:",
                "mr-IN": "मराठी भाषांतर:",
                "ta-IN": "தமிழ் மொழிபெயர்ப்பு:",
            }.get(norm_target, f"[{norm_target}]")
            restored = restore_glossary_terms(f"{mock_prefix} {protection.masked_text}", protection)
            return TranslationResult(
                source_text=cleaned,
                translated_text=restored,
                source_language_code="en-IN",
                target_language_code=norm_target,
                protected_terms=protection.protected_terms,
                request_id="mock-translate-001",
            )

        if not self.settings.has_sarvam_key():
            raise SarvamAPIError("SARVAM_API_KEY is missing or placeholder.")

        url = f"{self.settings.sarvam_base_url.rstrip('/')}/translate"
        headers = {
            "api-subscription-key": self.settings.sarvam_api_key,
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "input": protection.masked_text,
            "source_language_code": "en-IN",
            "target_language_code": norm_target,
            "model": self.settings.sarvam_translate_model,
            "mode": "code-mixed",
            "numerals_format": "international",
        }

        if self._http_client is not None:
            response = request_with_retry(
                self._http_client,
                "POST",
                url,
                headers=headers,
                json=payload,
            )
        else:
            with httpx.Client(timeout=30.0) as client:
                response = request_with_retry(
                    client,
                    "POST",
                    url,
                    headers=headers,
                    json=payload,
                )

        if response.status_code != 200:
            logger.error("Sarvam Translate failed: status=%s body=%s", response.status_code, response.text)
            raise SarvamAPIError(
                f"Sarvam Translate failed with HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response_body=response.text,
            )

        data: dict[str, Any] = response.json()
        raw_translated = str(data.get("translated_text") or "").strip()
        if not raw_translated:
            raise SarvamAPIError(
                "Sarvam Translate returned empty translated_text",
                status_code=response.status_code,
                response_body=response.text,
            )

        restored_text = restore_glossary_terms(raw_translated, protection)
        return TranslationResult(
            source_text=cleaned,
            translated_text=restored_text,
            source_language_code="en-IN",
            target_language_code=norm_target,
            protected_terms=protection.protected_terms,
            request_id=data.get("request_id"),
        )
