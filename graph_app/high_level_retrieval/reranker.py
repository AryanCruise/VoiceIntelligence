"""Cross-encoder rerankers: OpenRouter, local sentence-transformers, fake."""

from __future__ import annotations

import logging
import math
import re
import time
from abc import ABC, abstractmethod
from typing import Sequence

import httpx

from .config import HighLevelConfig, RerankConfig

log = logging.getLogger(__name__)


class Reranker(ABC):
    """score(query, texts) -> list[float] in the same order as texts."""

    @property
    @abstractmethod
    def label(self) -> str:
        ...

    @abstractmethod
    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        ...


class FakeReranker(Reranker):
    """Deterministic token-overlap scorer for tests only."""

    @property
    def label(self) -> str:
        return "fake/token-overlap"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        q_tokens = set(re.findall(r"[a-z0-9]+", (query or "").lower()))
        if not q_tokens:
            return [0.0 for _ in texts]
        out: list[float] = []
        for text in texts:
            t_tokens = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
            if not t_tokens:
                out.append(0.0)
                continue
            inter = len(q_tokens & t_tokens)
            union = len(q_tokens | t_tokens)
            jacc = inter / union if union else 0.0
            cov = inter / len(q_tokens) if q_tokens else 0.0
            out.append(0.5 * jacc + 0.5 * cov)
        return out


class OpenRouterReranker(Reranker):
    """POST /api/v1/rerank; map results by index → relevance_score."""

    def __init__(self, config: HighLevelConfig):
        self.config = config
        self.rc = config.rerank
        key = (config.settings.openrouter_api_key or "").strip()
        if not key:
            raise RuntimeError(
                "OPENROUTER_API_KEY is missing; cannot use openrouter reranker"
            )
        self._api_key = key
        self._model = self.rc.model or "cohere/rerank-v3.5"

    @property
    def label(self) -> str:
        return f"openrouter/{self._model}"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        if not texts:
            return []
        # Preserve order: fill scores by absolute index across chunks.
        scores = [0.0] * len(texts)
        chunk = max(1, int(self.rc.max_docs_per_request))
        batch = max(1, int(self.rc.batch_size))
        # Effective transport chunk is min(batch, max_docs_per_request)
        step = min(chunk, batch) if batch else chunk
        step = max(1, step)

        for start in range(0, len(texts), step):
            docs = list(texts[start : start + step])
            chunk_scores = self._request(query, docs)
            for i, s in enumerate(chunk_scores):
                scores[start + i] = s
        return scores

    def _request(self, query: str, documents: list[str]) -> list[float]:
        url = self.rc.openrouter_rerank_url
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/voiceintelligence",
            "X-Title": "VoiceIntelligence High-Level Retrieval",
        }
        payload = {
            "model": self._model,
            "query": query,
            "documents": documents,
            "top_n": len(documents),
        }
        last_err: Exception | None = None
        for attempt in range(self.rc.max_retries):
            try:
                with httpx.Client(timeout=120.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                if resp.status_code in (429, 500, 502, 503, 504):
                    wait = self.rc.retry_base_seconds * (2**attempt)
                    log.warning(
                        "rerank HTTP %s; retry in %.1fs (attempt %s)",
                        resp.status_code,
                        wait,
                        attempt + 1,
                    )
                    time.sleep(wait)
                    continue
                if resp.status_code >= 400:
                    raise RuntimeError(
                        f"OpenRouter rerank failed HTTP {resp.status_code}: "
                        f"{resp.text[:400]}"
                    )
                data = resp.json()
                return self._map_scores(data, len(documents))
            except (httpx.HTTPError, RuntimeError) as exc:
                last_err = exc
                wait = self.rc.retry_base_seconds * (2**attempt)
                log.warning("rerank error %s; retry in %.1fs", type(exc).__name__, wait)
                time.sleep(wait)
        raise RuntimeError(
            f"OpenRouter rerank unreachable after retries: {last_err}"
        )

    @staticmethod
    def _map_scores(data: dict, n: int) -> list[float]:
        results = data.get("results") or []
        scores = [0.0] * n
        seen: set[int] = set()
        for item in results:
            idx = item.get("index")
            if idx is None:
                continue
            idx = int(idx)
            if idx < 0 or idx >= n:
                continue
            # API may use relevance_score (JSON) or relevanceScore
            raw = item.get("relevance_score", item.get("relevanceScore"))
            if raw is None:
                raise RuntimeError(f"rerank result missing relevance_score: {item}")
            scores[idx] = float(raw)
            seen.add(idx)
        if len(seen) != n:
            log.warning(
                "rerank returned %s/%s indexed scores; missing filled as 0.0",
                len(seen),
                n,
            )
        return scores


class LocalCrossEncoderReranker(Reranker):
    """sentence-transformers CrossEncoder with sigmoid scores in [0, 1]."""

    def __init__(self, config: HighLevelConfig):
        self.config = config
        self.rc = config.rerank
        preferred = self.rc.local_model or "Qwen/Qwen3-Reranker-0.6B"
        fallback = "BAAI/bge-reranker-v2-m3"
        self._model_name = preferred
        self._model = None
        try:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(preferred)
            log.info("Loaded local CrossEncoder %s", preferred)
        except Exception as exc:  # noqa: BLE001 — fall back loudly
            log.error(
                "Failed to load %s (%s); falling back to %s",
                preferred,
                exc,
                fallback,
            )
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(fallback)
            self._model_name = fallback

    @property
    def label(self) -> str:
        return f"local/{self._model_name}"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        if not texts:
            return []
        import torch

        batch = max(1, int(self.rc.batch_size))
        out: list[float] = []
        for start in range(0, len(texts), batch):
            chunk = list(texts[start : start + batch])
            pairs = [(query, t) for t in chunk]
            raw = self._model.predict(
                pairs,
                activation_fn=torch.nn.Sigmoid(),
                convert_to_numpy=True,
            )
            for v in raw:
                out.append(float(v))
        return out


def build_reranker(config: HighLevelConfig) -> Reranker:
    provider = (config.rerank.provider or "openrouter").strip().lower()
    if provider == "fake":
        return FakeReranker()
    if provider == "local":
        return LocalCrossEncoderReranker(config)
    if provider == "openrouter":
        if not (config.settings.openrouter_api_key or "").strip().startswith("sk-or-"):
            return FakeReranker()
        return OpenRouterReranker(config)
    raise ValueError(
        f"Unknown rerank.provider '{provider}'. Use openrouter, local, or fake."
    )


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))
