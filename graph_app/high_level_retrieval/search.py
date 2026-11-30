"""OOP high-level searcher: embed query → doc_embedding → Document hits."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .config import HighLevelConfig  # sets graph_app on sys.path
from .neo4j_client import Neo4jDocumentStore
from ingest.ai import OpenRouterClient  # noqa: E402


@dataclass
class DocumentHit:
    """One Document result from high-level retrieval."""

    id: str
    score: float
    title: str | None
    ref: str | None
    card: str | None
    summary: str | None
    organisation: str | None
    department: str | None
    labels: list[str]
    issue_date: str | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> DocumentHit:
        return cls(
            id=row.get("id") or "",
            score=float(row.get("score") or 0.0),
            title=row.get("title"),
            ref=row.get("ref"),
            card=row.get("card"),
            summary=row.get("summary"),
            organisation=row.get("organisation"),
            department=row.get("department"),
            labels=list(row.get("labels") or []),
            issue_date=row.get("issue_date"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "score": self.score,
            "title": self.title,
            "ref": self.ref,
            "card": self.card,
            "summary": self.summary,
            "organisation": self.organisation,
            "department": self.department,
            "labels": self.labels,
            "issue_date": self.issue_date,
        }


class HighLevelSearcher:
    """High-level retrieval over HIRA Document nodes only."""

    def __init__(
        self,
        config: HighLevelConfig | None = None,
        *,
        top_k: int | None = None,
        embedder: OpenRouterClient | None = None,
        store: Neo4jDocumentStore | None = None,
    ):
        self.config = config or HighLevelConfig.from_project(
            top_k=top_k if top_k is not None else 5
        )
        if top_k is not None:
            self.config.top_k = top_k
        self._owns_embedder = embedder is None
        self._owns_store = store is None
        self.embedder = embedder or OpenRouterClient(self.config.settings)
        self.store = store or Neo4jDocumentStore(self.config)

    def close(self) -> None:
        if self._owns_store:
            self.store.close()

    def __enter__(self) -> HighLevelSearcher:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def embed_query(self, query: str) -> list[float]:
        text = (query or "").strip()
        if not text:
            raise ValueError("query must be a non-empty string")
        vectors, _spec = self.embedder.embed([text])
        if not vectors:
            raise RuntimeError("embedder returned no vector for query")
        vec = vectors[0]
        if len(vec) != self.config.embedding_dim:
            raise RuntimeError(
                f"query embedding dim {len(vec)} != configured {self.config.embedding_dim}"
            )
        return vec

    def search_documents(
        self, query: str, top_k: int | None = None
    ) -> list[DocumentHit]:
        """Embed `query` and search the Document-only vector index (vector stage)."""
        import re

        vec = self.embed_query(query)
        k = self.config.top_k if top_k is None else top_k
        rows = self.store.query_documents(vec, top_k=k)
        hits = [DocumentHit.from_row(r) for r in rows]
        for h in hits:
            if "Document" not in h.labels:
                raise RuntimeError(
                    f"doc_embedding returned non-Document node {h.id} labels={h.labels}"
                )
        if hasattr(self.store, "fetch_document_by_id"):
            m = re.search(r"\b(?:QSHE-H-C&I-G-(\d{1,2})|hira_(\d{1,2}))\b", query, re.IGNORECASE)
            if m:
                num = int(m.group(1) or m.group(2))
                target_id = f"hira_{num}"
                if not any(h.id == target_id for h in hits):
                    exact_row = self.store.fetch_document_by_id(target_id)
                    if exact_row:
                        hits.insert(0, DocumentHit.from_row(exact_row))
                        hits = hits[:k]
        return hits

    def search(self, query: str, top_k: int | None = None) -> list[DocumentHit]:
        return self.search_documents(query, top_k=top_k)

    def format_results(self, query: str, hits: list[DocumentHit]) -> str:
        lines = [
            "=== High-level Document retrieval ===",
            f"query: {query}",
            f"index: {self.config.index_name}",
            f"database: {self.config.database}",
            f"hits: {len(hits)}",
            "",
        ]
        preview = self.config.card_preview_chars
        for i, h in enumerate(hits, start=1):
            card = h.card or ""
            if len(card) > preview:
                card = card[:preview] + "…"
            lines.append(f"{i}. {h.id}  score={h.score:.4f}")
            lines.append(f"   title: {h.title}")
            lines.append(f"   ref: {h.ref}")
            lines.append(f"   org/dept: {h.organisation} / {h.department}")
            lines.append(f"   card: {card}")
            lines.append("")
        return "\n".join(lines)
