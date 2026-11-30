"""High-level retrieval runner for the graph_app sandbox — no CLI flags.

Edit variables below, then from repo root:

    python -m high_level_retrieval.main

(with PYTHONPATH including graph_app)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Literal

_FOLDER = Path(__file__).resolve().parent
_GRAPH_APP = _FOLDER.parent
_REPO_ROOT = _GRAPH_APP.parent
for _p in (_GRAPH_APP,):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from high_level_retrieval.calibrate import calibrate, format_calibration_table  # noqa: E402
from high_level_retrieval.compile_pack import pack_to_jsonable  # noqa: E402
from high_level_retrieval.config import HighLevelConfig, RerankConfig  # noqa: E402
from high_level_retrieval.pipeline import HighLevelPipeline, PipelineResult  # noqa: E402
from high_level_retrieval.search import HighLevelSearcher  # noqa: E402

RUN_MODE: Literal["search", "calibrate"] = "search"

QUERY = (
    "blocked impulse line on a differential pressure transmitter "
    "during maintenance on poisonous fuel gas field instruments"
)

TOP_K = 5
THRESHOLD: float | None = None
STAGE: Literal["vector", "full"] = "full"
PRINT_FORMAT: Literal["summary", "yaml", "json"] = "summary"
RERANK_PROVIDER: Literal["openrouter", "local", "fake"] = "openrouter"

CALIBRATE_QUESTIONS = _REPO_ROOT / "tests" / "high_level_questions.yaml"
CALIBRATE_GRID_STEPS = 15


class HighLevelRetrievalRunner:
    """Parameterised runner: pass query / k / threshold / stage as arguments."""

    def __init__(
        self,
        query: str,
        *,
        top_k: int = 5,
        threshold: float | None = None,
        stage: Literal["vector", "full"] = "full",
        print_format: Literal["summary", "yaml", "json"] = "summary",
        provider: str = "openrouter",
        config: HighLevelConfig | None = None,
        write_file: bool = True,
    ):
        self.query = query
        self.top_k = top_k
        self.threshold = threshold
        self.stage = stage
        self.print_format = print_format
        self.write_file = write_file

        if config is not None:
            self.config = config
            self.config.top_k = top_k
        else:
            rerank = RerankConfig(provider=provider)
            if threshold is not None:
                rerank.threshold = float(threshold)
            self.config = HighLevelConfig.from_project(top_k=top_k, rerank=rerank)

    def run(self) -> dict[str, Any] | PipelineResult:
        if self.stage == "vector":
            return self._run_vector()
        return self._run_full()

    def _run_vector(self) -> dict[str, Any]:
        with HighLevelSearcher(self.config, top_k=self.top_k) as searcher:
            hits = searcher.search_documents(self.query, top_k=self.top_k)
            text = searcher.format_results(self.query, hits)
            print(text)
            payload = {
                "query": self.query,
                "stage": "vector",
                "top_k": self.top_k,
                "hits": [h.to_dict() for h in hits],
            }
            if self.print_format == "json":
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            return payload

    def _run_full(self) -> PipelineResult:
        with HighLevelPipeline(self.config) as pipeline:
            result = pipeline.run(
                self.query,
                k=self.top_k,
                threshold=self.threshold,
                write_file=self.write_file,
            )
        self._print_pack(result)
        return result

    def _print_pack(self, result: PipelineResult) -> None:
        if self.print_format == "json":
            print(json.dumps(pack_to_jsonable(result.pack), indent=2, ensure_ascii=False))
            return
        if self.print_format == "yaml":
            print(result.yaml_text)
            return
        pack = result.pack
        print("=== High-level answer pack ===")
        print(f"query: {self.query}")
        print(f"matches: {pack['matches']}")
        print(f"reranker: {pack['settings']['reranker']}")
        print(f"threshold: {pack['settings']['threshold']}")
        print(f"units_scored: {pack['settings']['units_scored']}")
        print(f"units_passed: {pack['settings']['units_passed']}")
        print(f"results: {len(pack['results'])}")
        for row in pack["results"]:
            print(
                f"  - {row['doc_id']} relevance={row['relevance']} "
                f"passed_units={row['passed_units']}"
            )
        print(f"timings: {result.timings.to_dict()}")
        if result.output_path:
            print(f"wrote: {result.output_path}")


def run_calibration(
    *,
    questions_path: Path = CALIBRATE_QUESTIONS,
    top_k: int = TOP_K,
    provider: str = RERANK_PROVIDER,
    grid_steps: int = CALIBRATE_GRID_STEPS,
    threshold: float | None = THRESHOLD,
) -> dict[str, Any]:
    rerank = RerankConfig(provider=provider)
    if threshold is not None:
        rerank.threshold = float(threshold)
    cfg = HighLevelConfig.from_project(top_k=top_k, rerank=rerank)
    path = Path(questions_path)
    if not path.exists():
        raise FileNotFoundError(f"Questions file not found: {path}")
    report = calibrate(path, config=cfg, grid_steps=grid_steps)
    print(format_calibration_table(report))
    return report


def main() -> int:
    if RUN_MODE == "calibrate":
        run_calibration()
        return 0
    HighLevelRetrievalRunner(
        query=QUERY,
        top_k=TOP_K,
        threshold=THRESHOLD,
        stage=STAGE,
        print_format=PRINT_FORMAT,
        provider=RERANK_PROVIDER,
    ).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
