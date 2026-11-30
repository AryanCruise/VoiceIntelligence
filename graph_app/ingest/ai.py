"""OpenRouter AI client: model selection, embeddings, and chat.

Ingest uses embed() only. chat() is for the retrieval agent later.
Never log API keys or response secrets.
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Any, Sequence

import httpx
import numpy as np

from .config import Settings

log = logging.getLogger(__name__)

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
FAKE_MODEL = "fake"


@dataclass(frozen=True)
class ModelSpec:
    task: str
    tier: str
    model: str
    dimension: int | None = None
    modality: str = "text"


def select_model(
    settings: Settings,
    task: str,
    tier: str = "default",
    override: str | None = None,
) -> ModelSpec:
    """Choose a model from task + tier (config overrides defaults)."""
    task = task.lower().strip()
    tier = tier.lower().strip()

    if override:
        dim = settings.embedding_dim if task == "embed" else None
        return ModelSpec(task=task, tier=tier, model=override, dimension=dim)

    ai = settings.ai_models or {}
    if task == "embed":
        if tier == "fake":
            return ModelSpec(
                task="embed",
                tier="fake",
                model=FAKE_MODEL,
                dimension=settings.embedding_dim,
            )
        slug = (ai.get("embed") or {}).get(tier) or settings.embedding_model
        return ModelSpec(
            task="embed",
            tier=tier,
            model=slug,
            dimension=settings.embedding_dim,
        )

    if task == "chat":
        chat = ai.get("chat") or {}
        if tier == "strong":
            slug = chat.get("strong") or settings.chat_strong
        else:
            slug = chat.get(tier) or chat.get("default") or settings.chat_default
        return ModelSpec(task="chat", tier=tier, model=slug)

    raise ValueError(f"Unknown AI task '{task}'. Use 'embed' or 'chat'.")


def _l2_normalize(vectors: list[list[float]]) -> list[list[float]]:
    out: list[list[float]] = []
    for v in vectors:
        arr = np.asarray(v, dtype=np.float64)
        norm = float(np.linalg.norm(arr))
        if norm == 0.0:
            out.append(arr.tolist())
        else:
            out.append((arr / norm).tolist())
    return out


def fake_embed(texts: Sequence[str], dim: int) -> list[list[float]]:
    import re

    vectors: list[list[float]] = []
    for text in texts:
        arr = np.zeros(dim, dtype=np.float64)
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        features = list(tokens) + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
        for feat in features:
            h = hashlib.md5(feat.encode("utf-8")).digest()
            for k in range(0, 16, 4):
                word = int.from_bytes(h[k : k + 4], "little")
                idx = word % dim
                sign = 1.0 if ((word >> 31) & 1) == 0 else -1.0
                arr[idx] += sign

        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vals: list[float] = []
        seed = digest
        while len(vals) < dim:
            seed = hashlib.sha256(seed).digest()
            for b in seed:
                vals.append((b / 127.5) - 1.0)
                if len(vals) >= dim:
                    break
        scale = 1e-4 if features else 1.0
        arr += scale * np.asarray(vals[:dim], dtype=np.float64)
        vectors.append(arr.tolist())
    return _l2_normalize(vectors)


class OpenRouterClient:
    """Thin HTTP client for OpenRouter embeddings and chat completions."""

    def __init__(self, settings: Settings, timeout: float = 120.0):
        self.settings = settings
        self.timeout = timeout
        self._model_calls = 0

    @property
    def model_calls(self) -> int:
        return self._model_calls

    def reset_call_count(self) -> None:
        self._model_calls = 0

    def _headers(self) -> dict[str, str]:
        key = self.settings.openrouter_api_key
        if not key:
            raise RuntimeError(
                "OPENROUTER_API_KEY is missing. Set it in the environment or .env."
            )
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        if self.settings.openrouter_http_referer:
            headers["HTTP-Referer"] = self.settings.openrouter_http_referer
        if self.settings.openrouter_app_title:
            headers["X-Title"] = self.settings.openrouter_app_title
        return headers

    def _request_json(
        self,
        method: str,
        path: str,
        payload: dict[str, Any],
        retries: int = 4,
    ) -> dict[str, Any]:
        url = f"{OPENROUTER_BASE}{path}"
        last_err: Exception | None = None
        for attempt in range(retries):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.request(
                        method, url, headers=self._headers(), json=payload
                    )
                if resp.status_code in (429, 502):
                    wait = 2**attempt
                    log.warning(
                        "OpenRouter %s; retrying in %ss (attempt %s/%s)",
                        resp.status_code,
                        wait,
                        attempt + 1,
                        retries,
                    )
                    time.sleep(wait)
                    continue
                if resp.status_code >= 400:
                    # Do not include request headers (API key).
                    raise RuntimeError(
                        f"OpenRouter error {resp.status_code}: {resp.text[:500]}"
                    )
                self._model_calls += 1
                return resp.json()
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = exc
                wait = 2**attempt
                log.warning(
                    "OpenRouter transport error; retrying in %ss: %s", wait, exc
                )
                time.sleep(wait)
        raise RuntimeError(f"OpenRouter request failed after retries: {last_err}")

    def embed(
        self,
        texts: Sequence[str],
        *,
        tier: str | None = None,
        model: str | None = None,
        dimensions: int | None = None,
    ) -> tuple[list[list[float]], ModelSpec]:
        """Embed texts. Returns (normalized vectors, model_spec used)."""
        if not texts:
            spec = select_model(
                self.settings, "embed", tier or self.settings.embed_tier, model
            )
            return [], spec

        use_tier = tier or self.settings.embed_tier
        if not (self.settings.openrouter_api_key or "").strip().startswith("sk-or-"):
            use_tier = "fake"
        spec = select_model(self.settings, "embed", use_tier, model)
        dim = dimensions or spec.dimension or self.settings.embedding_dim

        if spec.model == FAKE_MODEL or use_tier == "fake":
            vectors = fake_embed(texts, dim)
            return vectors, ModelSpec(
                task="embed", tier="fake", model=FAKE_MODEL, dimension=dim
            )

        payload: dict[str, Any] = {
            "model": spec.model,
            "input": list(texts),
            "encoding_format": "float",
        }
        if dim:
            payload["dimensions"] = dim

        data = self._request_json("POST", "/embeddings", payload)
        items = sorted(data.get("data") or [], key=lambda x: x.get("index", 0))
        raw = [item["embedding"] for item in items]
        if len(raw) != len(texts):
            raise RuntimeError(
                f"OpenRouter returned {len(raw)} embeddings for {len(texts)} texts"
            )
        return _l2_normalize(raw), ModelSpec(
            task="embed",
            tier=spec.tier,
            model=data.get("model") or spec.model,
            dimension=dim,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        tier: str = "default",
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Chat completions for the future retrieval agent. Not used by ingest."""
        spec = select_model(self.settings, "chat", tier, model)
        payload: dict[str, Any] = {
            "model": spec.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        payload.update(kwargs)
        return self._request_json("POST", "/chat/completions", payload)


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    va = np.asarray(a, dtype=np.float64)
    vb = np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)
