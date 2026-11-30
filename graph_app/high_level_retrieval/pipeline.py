"""Full high-level pipeline: vector → graph collect → rerank → threshold pack."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .compile_pack import compile_answer_pack, pack_to_jsonable, pack_to_yaml
from .config import HighLevelConfig
from .graph_collect import DocBundle, Unit, collect_units_for_docs
from .neo4j_client import Neo4jDocumentStore
from .reranker import Reranker, build_reranker
from .search import DocumentHit, HighLevelSearcher

log = logging.getLogger(__name__)


@dataclass
class PipelineTimings:
    vector_ms: float = 0.0
    graph_ms: float = 0.0
    rerank_ms: float = 0.0

    @property
    def total_ms(self) -> float:
        return self.vector_ms + self.graph_ms + self.rerank_ms

    def to_dict(self) -> dict[str, float]:
        return {
            "vector_ms": round(self.vector_ms, 2),
            "graph_ms": round(self.graph_ms, 2),
            "rerank_ms": round(self.rerank_ms, 2),
            "total_ms": round(self.total_ms, 2),
        }


@dataclass
class PipelineResult:
    pack: dict[str, Any]
    yaml_text: str
    timings: PipelineTimings
    bundles: list[DocBundle] = field(default_factory=list)
    output_path: Path | None = None


class HighLevelPipeline:
    """Orchestrates vector search, graph expand, rerank, and YAML compilation."""

    def __init__(
        self,
        config: HighLevelConfig | None = None,
        *,
        searcher: HighLevelSearcher | None = None,
        store: Neo4jDocumentStore | None = None,
        reranker: Reranker | None = None,
    ):
        self.config = config or HighLevelConfig.from_project()
        self._owns_searcher = searcher is None
        self.searcher = searcher or HighLevelSearcher(self.config)
        # Prefer the searcher's store so we don't open two drivers.
        self.store = store or self.searcher.store
        self._owns_reranker = reranker is None
        self.reranker = reranker  # lazy-built on first full run if None

    def close(self) -> None:
        if self._owns_searcher:
            self.searcher.close()

    def __enter__(self) -> HighLevelPipeline:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _get_reranker(self) -> Reranker:
        if self.reranker is None:
            self.reranker = build_reranker(self.config)
        return self.reranker

    def search_documents(
        self, query: str, k: int | None = None
    ) -> list[DocumentHit]:
        self.store.ensure_doc_index()
        n = self.store.count_documents()
        if n == 0:
            raise RuntimeError(
                f"Empty graph: no Document nodes in database "
                f"'{self.config.database}'"
            )
        return self.searcher.search_documents(query, top_k=k)

    def run(
        self,
        query: str,
        *,
        k: int | None = None,
        threshold: float | None = None,
        write_file: bool = True,
        apply_threshold: bool = True,
    ) -> PipelineResult:
        """Run full pipeline. When apply_threshold=False, still scores all units
        but compiles with threshold=-inf so calibration can inspect scores.
        """
        text = (query or "").strip()
        if not text:
            raise ValueError("query must be a non-empty string")

        timings = PipelineTimings()
        top_k = self.config.top_k if k is None else k
        thr = (
            self.config.rerank.threshold if threshold is None else float(threshold)
        )

        t0 = time.perf_counter()
        hits = self.search_documents(text, k=top_k)
        timings.vector_ms = (time.perf_counter() - t0) * 1000

        hit_rows = [h.to_dict() for h in hits]
        # ensure issue_date present on dict (search may have it)
        for h, row in zip(hits, hit_rows):
            if hasattr(h, "issue_date"):
                row["issue_date"] = h.issue_date

        t1 = time.perf_counter()
        bundles = collect_units_for_docs(self.store, hit_rows)
        timings.graph_ms = (time.perf_counter() - t1) * 1000

        all_units: list[Unit] = []
        for b in bundles:
            all_units.extend(b.units)

        reranker = self._get_reranker()
        t2 = time.perf_counter()
        if all_units:
            scores = reranker.score(text, [u.rerank_text for u in all_units])
            if len(scores) != len(all_units):
                raise RuntimeError(
                    f"reranker returned {len(scores)} scores for "
                    f"{len(all_units)} units"
                )
            for unit, sc in zip(all_units, scores):
                unit.score = float(sc)
        timings.rerank_ms = (time.perf_counter() - t2) * 1000

        compile_thr = thr if apply_threshold else float("-inf")
        pack = compile_answer_pack(
            text,
            bundles,
            threshold=compile_thr,
            vector_top_k=top_k,
            reranker_label=reranker.label,
            max_units_total=self.config.rerank.max_units_total,
            max_units_per_hira=self.config.rerank.max_units_per_hira,
        )
        if not apply_threshold:
            # Restore the real threshold in settings for inspection
            pack["settings"]["threshold"] = thr
            pack["settings"]["threshold_applied"] = False

        yaml_text = pack_to_yaml(pack)
        out_path: Path | None = None
        if write_file and apply_threshold:
            out_path = self.write_answer_pack(yaml_text)

        return PipelineResult(
            pack=pack,
            yaml_text=yaml_text,
            timings=timings,
            bundles=bundles,
            output_path=out_path,
        )

    def write_answer_pack(self, yaml_text: str) -> Path:
        """Reset and overwrite the single answer_pack.yaml for this query."""
        results_dir = self.config.results_dir
        results_dir.mkdir(parents=True, exist_ok=True)
        path = self.config.answer_pack_path
        if path.exists():
            path.unlink()
        path.write_text(yaml_text, encoding="utf-8")
        log.info("wrote answer pack: %s (%s chars)", path, len(yaml_text))
        return path

    def score_all_units_for_calibration(
        self, query: str, k: int | None = None
    ) -> tuple[list[DocBundle], PipelineTimings, str]:
        """Steps 1–3 only; returns scored bundles (no threshold filter)."""
        result = self.run(
            query, k=k, write_file=False, apply_threshold=False
        )
        return result.bundles, result.timings, result.pack["settings"]["reranker"]
