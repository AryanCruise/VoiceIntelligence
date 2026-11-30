from __future__ import annotations

import json
import re
from typing import Any, Callable, Literal

import httpx
from sarvamai import SarvamAI

from voice_intelligence.config import Settings, get_settings
from voice_intelligence.logging_utils import get_logger
from voice_intelligence.resilience import call_with_retry, request_with_retry

logger = get_logger("llm")

ModelTier = Literal["fast", "reasoner"]

_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


class LLMError(RuntimeError):
    pass


def extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    match = _JSON_BLOCK_RE.search(cleaned)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise LLMError(f"Model output did not contain a valid JSON object: {raw_text[:200]}")


class ConfigurableLLMClient:
    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.Client | None = None,
        custom_responder: Callable[[str, str, str], dict[str, Any]] | None = None,
        session_affinity_id: str = "hira-plant-voice-session-v1",
    ) -> None:
        self.settings = settings or get_settings()
        self._http_client = http_client
        self._custom_responder = custom_responder
        self.session_affinity_id = session_affinity_id
        self.last_provider_cached_tokens: int = 0

    def _resolve_model(self, tier: ModelTier) -> str:
        if tier == "reasoner":
            return self.settings.active_reasoner_model
        return self.settings.active_fast_model

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        tier: ModelTier = "fast",
    ) -> dict[str, Any]:
        model = self._resolve_model(tier)
        if self._custom_responder is not None:
            return self._custom_responder(system_prompt, user_prompt, model)

        provider = self.settings.llm_provider
        if provider == "mock":
            return self._call_mock(user_prompt)
        if provider == "sarvam":
            return self._call_sarvam(system_prompt, user_prompt, model)
        if provider == "openai":
            return self._call_openai_compatible(
                base_url=self.settings.openai_base_url,
                api_key=self.settings.openai_api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
        if provider == "groq":
            return self._call_openai_compatible(
                base_url="https://api.groq.com/openai/v1",
                api_key=self.settings.groq_api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
        if provider == "gemini":
            return self._call_gemini(system_prompt, user_prompt, model)
        if provider == "ollama":
            return self._call_ollama(system_prompt, user_prompt, model)

        raise LLMError(f"Unsupported LLM provider: {provider}")

    def _call_sarvam(self, system_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        if not self.settings.has_sarvam_key():
            raise LLMError("SARVAM_API_KEY is missing or placeholder.")

        if self._http_client is not None:
            url = f"{self.settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
            headers = {
                "api-subscription-key": self.settings.sarvam_api_key,
                "Content-Type": "application/json",
                "x-session-affinity": self.session_affinity_id,
            }
            payload: dict[str, Any] = {
                "model": model,
                "temperature": 0.0,
                "max_tokens": 1024,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            if model == "sarvam-105b":
                payload["reasoning_effort"] = "low"
            response = request_with_retry(
                self._http_client,
                "POST",
                url,
                headers=headers,
                json=payload,
            )
            if response.status_code != 200:
                raise LLMError(f"Sarvam chat HTTP {response.status_code}: {response.text}")
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return extract_json_object(str(content))

        if getattr(self, "_sarvam_sdk_client", None) is None:
            self._sarvam_sdk_client = SarvamAI(api_subscription_key=self.settings.sarvam_api_key)
        client = self._sarvam_sdk_client
        kwargs: dict[str, Any] = {
            "model": model,
            "temperature": 0.0,
            "max_tokens": 1024,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if model == "sarvam-105b":
            kwargs["reasoning_effort"] = "low"
        res = call_with_retry(lambda: client.chat.completions(**kwargs))
        content = res.choices[0].message.content or ""
        return extract_json_object(str(content))

    def _call_openai_compatible(
        self,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if not api_key or api_key.startswith("your_"):
            raise LLMError(f"API key for {base_url} is missing or placeholder.")

        url = f"{base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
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
            raise LLMError(f"OpenAI-compatible chat HTTP {response.status_code}: {response.text}")

        data = response.json()
        usage = data.get("usage") or {}
        prompt_details = usage.get("prompt_tokens_details") or {}
        self.last_provider_cached_tokens = int(prompt_details.get("cached_tokens", 0) or 0)
        content = data["choices"][0]["message"]["content"]
        return extract_json_object(str(content))

    def _call_gemini(self, system_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        api_key = self.settings.gemini_api_key.strip()
        if not api_key or api_key.startswith("your_"):
            raise LLMError("GEMINI_API_KEY is missing or placeholder.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
            },
        }
        if self._http_client is not None:
            response = self._http_client.post(url, params={"key": api_key}, json=payload)
        else:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, params={"key": api_key}, json=payload)

        if response.status_code != 200:
            raise LLMError(f"Gemini HTTP {response.status_code}: {response.text}")

        data = response.json()
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        return extract_json_object(str(content))

    def _call_ollama(self, system_prompt: str, user_prompt: str, model: str) -> dict[str, Any]:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        payload = {
            "model": model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if self._http_client is not None:
            response = self._http_client.post(url, json=payload)
        else:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, json=payload)

        if response.status_code != 200:
            raise LLMError(f"Ollama HTTP {response.status_code}: {response.text}")

        data = response.json()
        content = data["message"]["content"]
        return extract_json_object(str(content))

    def _call_mock(self, user_prompt: str) -> dict[str, Any]:
        parts = user_prompt.split("[WORKER QUESTION]")
        chunks_part = parts[0]
        question_part = parts[1] if len(parts) > 1 else ""
        doc_match = re.search(r"Document ID:\s*([A-Z0-9&-]+)", chunks_part)
        sec_match = re.search(r"Section:\s*([^\n]+)", chunks_part)
        if not doc_match:
            return {
                "found": False,
                "answer_en": "Not found in documents, ask your supervisor.",
                "citations": [],
            }
        doc_id = doc_match.group(1).strip()
        section = sec_match.group(1).strip() if sec_match else "1.0 Activity"
        content_lines = [
            ln.strip()
            for ln in chunks_part.splitlines()
            if ln.strip()
            and not ln.startswith("---")
            and not ln.startswith("[")
            and not ln.startswith("Safety Critical:")
            and not ln.startswith("Output valid JSON")
            and not ln.startswith("Preserve all numbers")
        ]
        stop_words = {
            "in", "what", "is", "the", "of", "to", "and", "for", "on", "with", "are", "how", "qshe"
        }
        q_tokens = {
            tok.lower()
            for tok in re.findall(r"[a-zA-Z0-9]+", question_part)
            if len(tok) >= 3 and tok.lower() not in stop_words
        }
        scored_lines = sorted(
            content_lines,
            key=lambda ln: (
                sum(2 for tok in q_tokens if tok in ln.lower())
                + (3 if re.search(r"\b\d+\s*(?:ppm|db|minutes|hours|bar|kg)\b", ln.lower()) else 0)
            ),
            reverse=True,
        )
        selected = scored_lines[:6] if scored_lines else content_lines[:5]
        quote = selected[0] if selected else doc_id
        summary = " ".join(selected) if selected else quote
        return {
            "found": True,
            "answer_en": summary,
            "citations": [{"doc_id": doc_id, "section": section, "quote": quote}],
        }
