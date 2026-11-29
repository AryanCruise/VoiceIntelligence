"""Tool-facing API for the thinking agent (no LLM inside this module)."""

from __future__ import annotations

from typing import Any

from .compile_pack import pack_to_jsonable
from .config import HighLevelConfig
from .pipeline import HighLevelPipeline

SEARCH_HIRA_HIGH_DESCRIPTION = (
    "Broad search over HIRA documents. Returns a compiled YAML pack containing "
    "every hazard, control, legal item and term relevant to the query, grouped "
    "by HIRA, with scores. Use for situational or general questions. Answer "
    "from this pack; call read_hira only if you need more sections of a HIRA."
)


def search_hira_high(
    query: str,
    k: int | None = None,
    *,
    threshold: float | None = None,
    config: HighLevelConfig | None = None,
    write_file: bool = True,
) -> str:
    """Run the full high-level pipeline and return YAML text."""
    cfg = config or HighLevelConfig.from_project(top_k=k if k is not None else 5)
    if k is not None:
        cfg.top_k = k
    with HighLevelPipeline(cfg) as pipeline:
        result = pipeline.run(
            query, k=k, threshold=threshold, write_file=write_file
        )
        return result.yaml_text


def search_hira_high_dict(
    query: str,
    k: int | None = None,
    *,
    threshold: float | None = None,
    config: HighLevelConfig | None = None,
    write_file: bool = True,
) -> dict[str, Any]:
    """Same as search_hira_high but returns a JSON-serialisable dict."""
    cfg = config or HighLevelConfig.from_project(top_k=k if k is not None else 5)
    if k is not None:
        cfg.top_k = k
    with HighLevelPipeline(cfg) as pipeline:
        result = pipeline.run(
            query, k=k, threshold=threshold, write_file=write_file
        )
        return pack_to_jsonable(result.pack)


TOOL_DEFINITIONS = [
    {
        "name": "search_hira_high",
        "description": SEARCH_HIRA_HIGH_DESCRIPTION,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "k": {"type": "integer", "description": "Vector top-k override"},
            },
            "required": ["query"],
        },
    }
]
