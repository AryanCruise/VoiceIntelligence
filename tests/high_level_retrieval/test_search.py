"""Unit tests for high-level Document retrieval (no live Neo4j/OpenRouter required)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_HLR = _ROOT / "high level retrieval"
for _p in (_ROOT, _HLR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from search import DocumentHit, HighLevelSearcher  # noqa: E402


class _FakeEmbedder:
    def __init__(self, dim: int = 1536):
        self.dim = dim
        self.calls: list[str] = []

    def embed(self, texts):
        self.calls.extend(texts)
        vec = [0.0] * self.dim
        vec[0] = 1.0
        return [vec for _ in texts], type("S", (), {"model": "fake"})()


class _FakeStore:
    def __init__(self, rows=None):
        self.rows = rows or [
            {
                "id": "hira_1",
                "ref": "QSHE-H-C&I-G-01",
                "title": "MAINTENANCE OF FIELD INSTRUMENTS",
                "card": "card text",
                "summary": "summary",
                "organisation": "RINL - VSP",
                "department": "Instrumentation Department",
                "labels": ["Document", "Anchor"],
                "score": 0.91,
            }
        ]
        self.last_vec = None
        self.last_k = None
        self.closed = False

    def query_documents(self, embedding, top_k=None):
        self.last_vec = embedding
        self.last_k = top_k
        return list(self.rows)

    def close(self):
        self.closed = True


def test_document_hit_from_row():
    hit = DocumentHit.from_row(
        {
            "id": "hira_1",
            "score": 0.5,
            "title": "T",
            "ref": "R",
            "card": "C",
            "summary": "S",
            "organisation": "O",
            "department": "D",
            "labels": ["Document", "Anchor"],
        }
    )
    assert hit.id == "hira_1"
    assert hit.score == 0.5
    assert "Document" in hit.labels
    assert hit.to_dict()["id"] == "hira_1"


def test_search_rejects_empty_query():
    embedder = _FakeEmbedder()
    store = _FakeStore()
    # Minimal config stub: HighLevelSearcher needs config.settings.embedding_dim
    from ingest.config import load_settings
    from config import HighLevelConfig

    cfg = HighLevelConfig(settings=load_settings(), top_k=3)
    searcher = HighLevelSearcher(cfg, embedder=embedder, store=store)
    with pytest.raises(ValueError):
        searcher.search("   ")


def test_search_returns_document_hits_only():
    from ingest.config import load_settings
    from config import HighLevelConfig

    cfg = HighLevelConfig(settings=load_settings(), top_k=3)
    embedder = _FakeEmbedder(dim=cfg.embedding_dim)
    store = _FakeStore()
    searcher = HighLevelSearcher(cfg, top_k=3, embedder=embedder, store=store)
    hits = searcher.search("fuel gas instrument maintenance")
    assert len(hits) == 1
    assert hits[0].id == "hira_1"
    assert store.last_k == 3
    assert len(store.last_vec) == cfg.embedding_dim
    assert embedder.calls == ["fuel gas instrument maintenance"]


def test_search_rejects_non_document_row():
    from ingest.config import load_settings
    from config import HighLevelConfig

    cfg = HighLevelConfig(settings=load_settings(), top_k=1)
    bad = _FakeStore(
        rows=[
            {
                "id": "term:x",
                "score": 1.0,
                "title": None,
                "ref": None,
                "card": "x",
                "summary": None,
                "organisation": None,
                "department": None,
                "labels": ["Term", "Anchor"],
            }
        ]
    )
    searcher = HighLevelSearcher(
        cfg, embedder=_FakeEmbedder(dim=cfg.embedding_dim), store=bad
    )
    with pytest.raises(RuntimeError, match="non-Document"):
        searcher.search("anything")


def test_format_results_includes_query():
    from ingest.config import load_settings
    from config import HighLevelConfig

    cfg = HighLevelConfig(settings=load_settings(), top_k=1)
    searcher = HighLevelSearcher(
        cfg,
        embedder=_FakeEmbedder(dim=cfg.embedding_dim),
        store=_FakeStore(),
    )
    hits = searcher.search("q")
    text = searcher.format_results("q", hits)
    assert "High-level Document retrieval" in text
    assert "hira_1" in text
