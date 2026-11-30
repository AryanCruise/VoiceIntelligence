from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Sequence

from pydantic import BaseModel, Field

from voice_intelligence.chunking import HIRAChunk
from voice_intelligence.logging_utils import get_logger

logger = get_logger("store")

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-&./][a-z0-9]+)*")
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "to",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "with",
    }
)


class LocalHashEmbeddingFunction:
    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local_hash_embedding_v1"

    def get_config(self) -> dict[str, Any]:
        return {"dim": self.dim}

    @classmethod
    def build_from_config(cls, config: dict[str, Any]) -> LocalHashEmbeddingFunction:
        return cls(dim=int(config.get("dim", 512)))

    def _hash_feature(self, feature: str) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "little")
        bucket = value % self.dim
        sign = 1.0 if ((value >> 31) & 1) == 0 else -1.0
        return bucket, sign

    def _embed_text(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        lowered = text.lower()
        tokens = [t for t in _TOKEN_RE.findall(lowered) if t not in _STOPWORDS]

        if not tokens:
            vec[0] = 1.0
            return vec

        for idx, tok in enumerate(tokens):
            has_digit = any(ch.isdigit() for ch in tok)
            weight = 2.2 if has_digit else 1.0
            bucket, sign = self._hash_feature(f"u:{tok}")
            vec[bucket] += sign * weight

            if idx + 1 < len(tokens):
                bigram = f"b:{tok}_{tokens[idx + 1]}"
                b_bucket, b_sign = self._hash_feature(bigram)
                vec[b_bucket] += b_sign * 1.4

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            vec = [v / norm for v in vec]
        return vec

    def __call__(self, input: Sequence[str]) -> list[list[float]]:
        return [self._embed_text(doc) for doc in input]


class RetrievedChunk(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    department: str
    section: str
    source_tier: str
    safety_critical: bool
    text: str
    distance: float = Field(default=0.0)


class HIRAChromaStore:
    def __init__(
        self,
        persist_dir: Path | str = Path(".chroma"),
        collection_name: str = "hira_knowledge",
        in_memory: bool = False,
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.collection_name = collection_name
        self.in_memory = in_memory
        self._embed_fn = LocalHashEmbeddingFunction(dim=512)
        self._records: dict[str, dict[str, Any]] = {}
        self._persist_file = self.persist_dir / f"{self.collection_name}.json"

        if not self.in_memory and self._persist_file.exists():
            try:
                loaded = json.loads(self._persist_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._records = loaded
            except Exception:
                self._records = {}

    def _save(self) -> None:
        if self.in_memory:
            return
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._persist_file.write_text(
            json.dumps(self._records, ensure_ascii=False),
            encoding="utf-8",
        )

    def count(self) -> int:
        return len(self._records)

    def upsert_chunks(self, chunks: Sequence[HIRAChunk], batch_size: int = 64) -> int:
        if not chunks:
            return 0

        for c in chunks:
            self._records[c.chunk_id] = {
                "id": c.chunk_id,
                "text": c.text,
                "metadata": c.to_chroma_metadata(),
                "vec": self._embed_fn._embed_text(c.text),
            }
        self._save()
        logger.info(
            "Upserted %d chunks into collection=%s (total_count=%d)",
            len(chunks),
            self.collection_name,
            self.count(),
        )
        return len(chunks)

    def query(
        self,
        query_text: str,
        top_k: int = 4,
        doc_id: str | None = None,
        source_tier: str | None = None,
    ) -> list[RetrievedChunk]:
        if not self._records:
            return []

        q_vec = self._embed_fn._embed_text(query_text)
        scored: list[tuple[float, dict[str, Any]]] = []
        for rec in self._records.values():
            meta = rec.get("metadata") or {}
            if doc_id and str(meta.get("doc_id", "")) != doc_id:
                continue
            if source_tier and str(meta.get("source_tier", "")) != source_tier:
                continue
            r_vec = rec.get("vec") or []
            dot = sum(a * b for a, b in zip(q_vec, r_vec))
            dist = max(0.0, 1.0 - dot)
            scored.append((dist, rec))

        scored.sort(key=lambda item: item[0])
        results: list[RetrievedChunk] = []
        for dist, rec in scored[:top_k]:
            meta = rec.get("metadata") or {}
            results.append(
                RetrievedChunk(
                    chunk_id=str(rec.get("id", "")),
                    doc_id=str(meta.get("doc_id", "")),
                    title=str(meta.get("title", "")),
                    department=str(meta.get("department", "Instrumentation Department")),
                    section=str(meta.get("section", "")),
                    source_tier=str(meta.get("source_tier", "hira_verbatim")),
                    safety_critical=bool(meta.get("safety_critical", False)),
                    text=str(rec.get("text", "")),
                    distance=round(float(dist), 4),
                )
            )
        return results
