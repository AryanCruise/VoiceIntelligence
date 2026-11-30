"""Configuration for high-level Document retrieval + rerank pack (graph_app copy)."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

# graph_app/ is the parent — use copied ingest, never root ingest
_FOLDER = Path(__file__).resolve().parent
_GRAPH_APP_ROOT = _FOLDER.parent
if str(_GRAPH_APP_ROOT) not in sys.path:
    sys.path.insert(0, str(_GRAPH_APP_ROOT))

from ingest.config import Settings, load_settings  # noqa: E402
from ingest.db import DOC_VECTOR_INDEX  # noqa: E402


@dataclass
class RerankConfig:
    """Cross-encoder rerank settings."""

    provider: str = "openrouter"  # openrouter | local | fake
    model: str = "cohere/rerank-v3.5"
    local_model: str = "Qwen/Qwen3-Reranker-0.6B"
    # MUST calibrate. Observed suggestion ~0.593 for cohere/rerank-v3.5.
    threshold: float = 0.5
    batch_size: int = 32
    max_docs_per_request: int = 100
    max_units_total: int = 40
    max_units_per_hira: int = 25
    openrouter_rerank_url: str = "https://openrouter.ai/api/v1/rerank"
    max_retries: int = 5
    retry_base_seconds: float = 1.0


@dataclass
class HighLevelConfig:
    """Settings for Document vector search + graph/rerank pack compilation."""

    settings: Settings
    index_name: str = DOC_VECTOR_INDEX
    top_k: int = 5
    card_preview_chars: int = 240
    rerank: RerankConfig = field(default_factory=RerankConfig)
    results_dir: Path = field(
        default_factory=lambda: _FOLDER / "retrieval results"
    )
    results_filename: str = "answer_pack.yaml"

    @classmethod
    def from_project(
        cls,
        top_k: int = 5,
        *,
        rerank: RerankConfig | None = None,
    ) -> HighLevelConfig:
        return cls(
            settings=load_settings(),
            top_k=top_k,
            rerank=rerank or RerankConfig(),
        )

    @property
    def embedding_dim(self) -> int:
        return self.settings.embedding_dim

    @property
    def database(self) -> str:
        return self.settings.neo4j_database

    @property
    def answer_pack_path(self) -> Path:
        return self.results_dir / self.results_filename

    def reranker_label(self) -> str:
        rc = self.rerank
        if rc.provider == "local":
            return f"local/{rc.local_model}"
        if rc.provider == "fake":
            return "fake/token-overlap"
        return f"{rc.provider}/{rc.model}"
