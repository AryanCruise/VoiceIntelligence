"""Local ChromaDB vector store and zero-cost deterministic embedding function for HIRA chunks."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any, Sequence

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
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


class LocalHashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Zero-cost, deterministic L2-normalized feature-hashing embedding function (512-dim).

    Preserves exact industrial alphanumeric identifiers (e.g. QSHE-H-C&I-G-01, SG-21, 50 ppm, RAL-4),
    domain unigrams, and word bigrams without requiring external API calls or model downloads.
    """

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
            # Boost alphanumeric codes, standards, and numbers (e.g., qshe-h-c&i-g-01, sg-21, 50)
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

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_text(doc) for doc in input]


class RetrievedChunk(BaseModel):
    """A chunk returned from ChromaDB retrieval along with its metadata and distance."""

    chunk_id: str
    doc_id: str
    title: str
    department: str
    section: str
    source_tier: str
    safety_critical: bool
    text: str
    distance: float = Field(default=0.0, description="Vector distance (lower means more similar)")


class HIRAChromaStore:
    """Wrapper around a local ChromaDB collection for HIRA/SOP chunks."""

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

        if in_memory:
            self._client = chromadb.EphemeralClient()
        else:
            self.persist_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(self.persist_dir))

        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self._embed_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        """Return total number of chunks currently stored in the collection."""
        return int(self._collection.count())

    def upsert_chunks(self, chunks: Sequence[HIRAChunk], batch_size: int = 64) -> int:
        """Idempotently upsert HIRAChunks into the Chroma collection by deterministic chunk_id."""
        if not chunks:
            return 0

        total_upserted = 0
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            self._collection.upsert(
                ids=[c.chunk_id for c in batch],
                documents=[c.text for c in batch],
                metadatas=[c.to_chroma_metadata() for c in batch],
            )
            total_upserted += len(batch)

        logger.info(
            "Upserted %d chunks into collection=%s (total_count=%d)",
            total_upserted,
            self.collection_name,
            self.count(),
        )
        return total_upserted

    def query(
        self,
        query_text: str,
        top_k: int = 4,
        doc_id: str | None = None,
        source_tier: str | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve top_k relevant HIRA chunks with optional metadata filtering."""
        total = self.count()
        if total == 0:
            return []

        where_clauses: list[dict[str, Any]] = []
        if doc_id:
            where_clauses.append({"doc_id": doc_id})
        if source_tier:
            where_clauses.append({"source_tier": source_tier})

        where_filter: dict[str, Any] | None = None
        if len(where_clauses) == 1:
            where_filter = where_clauses[0]
        elif len(where_clauses) > 1:
            where_filter = {"$and": where_clauses}

        n_results = min(top_k, total)
        raw = self._collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_filter,
        )

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        distances = (raw.get("distances") or [[]])[0]

        results: list[RetrievedChunk] = []
        for idx, chunk_id in enumerate(ids):
            meta = metas[idx] or {}
            dist = float(distances[idx]) if idx < len(distances) and distances[idx] is not None else 0.0
            results.append(
                RetrievedChunk(
                    chunk_id=str(chunk_id),
                    doc_id=str(meta.get("doc_id", "")),
                    title=str(meta.get("title", "")),
                    department=str(meta.get("department", "Instrumentation Department")),
                    section=str(meta.get("section", "")),
                    source_tier=str(meta.get("source_tier", "hira_verbatim")),
                    safety_critical=bool(meta.get("safety_critical", False)),
                    text=str(docs[idx]),
                    distance=round(dist, 4),
                )
            )
        return results
