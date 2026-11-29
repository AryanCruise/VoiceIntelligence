"""Neo4j high-level retrieval adapter for the graph_app website sandbox.

Converts search_hira_high packs into RetrievedChunk lists for the existing
QA / verifier path. Does not use Chroma.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from voice_intelligence import stage_log
from voice_intelligence.store import RetrievedChunk

# Ensure graph_app is on path so high_level_retrieval + ingest resolve to copies
_GRAPH_APP = Path(__file__).resolve().parents[2]
if str(_GRAPH_APP) not in sys.path:
    sys.path.insert(0, str(_GRAPH_APP))

from high_level_retrieval.compile_pack import pack_to_yaml  # noqa: E402
from high_level_retrieval.config import HighLevelConfig, RerankConfig  # noqa: E402
from high_level_retrieval.tools import search_hira_high_dict  # noqa: E402


@dataclass
class GraphRetrievalResult:
    chunks: list[RetrievedChunk]
    pack: dict[str, Any]
    yaml_text: str


def _ensure_graph_env() -> None:
    from ingest.config import load_settings

    settings = load_settings()
    if not settings.neo4j_uri:
        raise RuntimeError("NEO4J_URI is not set (required for graph_app retrieval)")
    if not (settings.openrouter_api_key or "").strip():
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set (required for embed + rerank)"
        )


def _text_join(*parts: Any) -> str:
    lines: list[str] = []
    for p in parts:
        if p is None:
            continue
        s = str(p).strip()
        if s and s != "None":
            lines.append(s)
    return "\n".join(lines)


def pack_to_chunks(pack: dict[str, Any]) -> list[RetrievedChunk]:
    """Flatten pack results into RetrievedChunk rows for verifier / citations."""
    chunks: list[RetrievedChunk] = []
    if not pack.get("matches"):
        return chunks

    for result in pack.get("results") or []:
        doc_id = str(result.get("doc_id") or "")
        title = str(result.get("title") or doc_id)
        department = str(result.get("department") or "")
        score = float(result.get("relevance") or 0.0)
        distance = max(0.0, 1.0 - score)

        for hz in result.get("hazards") or []:
            hz_id = str(hz.get("id") or f"{doc_id}:hazard")
            hz_text = _text_join(
                f"Situation: {hz.get('situation')}" if hz.get("situation") else None,
                f"Harm: {hz.get('harm')}" if hz.get("harm") else None,
                f"Explanation: {hz.get('explanation')}" if hz.get("explanation") else None,
            )
            if hz_text:
                chunks.append(
                    RetrievedChunk(
                        chunk_id=hz_id,
                        doc_id=doc_id,
                        title=title,
                        department=department,
                        section="hazard",
                        source_tier="hira_verbatim",
                        safety_critical=True,
                        text=hz_text,
                        distance=distance
                        if not hz.get("context_only")
                        else distance + 0.05,
                    )
                )
            for ctrl in hz.get("controls") or []:
                cid = str(ctrl.get("id") or f"{hz_id}:control")
                c_text = _text_join(
                    ctrl.get("text"),
                    f"Explanation: {ctrl.get('explanation')}"
                    if ctrl.get("explanation")
                    else None,
                )
                if not c_text:
                    continue
                c_score = float(ctrl.get("score") or score)
                chunks.append(
                    RetrievedChunk(
                        chunk_id=cid,
                        doc_id=doc_id,
                        title=title,
                        department=department,
                        section="control",
                        source_tier="hira_verbatim",
                        safety_critical=True,
                        text=c_text,
                        distance=max(0.0, 1.0 - c_score),
                    )
                )

        for legal in result.get("legal") or []:
            lid = str(legal.get("id") or f"{doc_id}:legal")
            l_text = _text_join(
                f"Ref: {legal.get('ref')}" if legal.get("ref") else None,
                legal.get("text"),
                f"Requires: {legal.get('requires')}" if legal.get("requires") else None,
            )
            if not l_text:
                continue
            l_score = float(legal.get("score") or score)
            chunks.append(
                RetrievedChunk(
                    chunk_id=lid,
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="legal",
                    source_tier="hira_verbatim",
                    safety_critical=True,
                    text=l_text,
                    distance=max(0.0, 1.0 - l_score),
                )
            )

        for term in result.get("terms") or []:
            key = str(term.get("key") or "term")
            tid = f"{doc_id}:term:{key}"
            t_text = _text_join(
                f"Name: {term.get('name')}" if term.get("name") else None,
                term.get("meaning"),
                f"Role in this HIRA: {term.get('role_in_this_hira')}"
                if term.get("role_in_this_hira")
                else None,
            )
            if not t_text:
                continue
            t_score = float(term.get("score") or score)
            chunks.append(
                RetrievedChunk(
                    chunk_id=tid,
                    doc_id=doc_id,
                    title=title,
                    department=department,
                    section="term",
                    source_tier="hira_verbatim",
                    safety_critical=False,
                    text=t_text,
                    distance=max(0.0, 1.0 - t_score),
                )
            )

    chunks.sort(key=lambda c: c.distance)
    return chunks


def retrieve_pack_as_chunks(
    query: str,
    *,
    top_k: int = 5,
    threshold: float | None = None,
    provider: str = "openrouter",
) -> GraphRetrievalResult:
    """Run high-level retrieval and adapt to chunks + YAML context."""
    _ensure_graph_env()
    rerank = RerankConfig(provider=provider)
    if threshold is not None:
        rerank.threshold = float(threshold)
    cfg = HighLevelConfig.from_project(top_k=top_k, rerank=rerank)
    stage_log.stage(
        "graph_retrieval_start",
        query=query,
        top_k=top_k,
        threshold=threshold if threshold is not None else cfg.rerank.threshold,
        provider=provider,
    )
    pack = search_hira_high_dict(
        query,
        k=top_k,
        threshold=threshold if threshold is not None else cfg.rerank.threshold,
        config=cfg,
        write_file=True,
    )
    yaml_text = pack_to_yaml(pack)
    # Re-dump via yaml for stable string if pack_to_yaml uses custom types
    if not isinstance(yaml_text, str):
        yaml_text = yaml.safe_dump(pack, sort_keys=False, allow_unicode=True)
    chunks = pack_to_chunks(pack)
    stage_log.stage(
        "graph_retrieval_done",
        matches=pack.get("matches"),
        settings=pack.get("settings"),
        result_doc_ids=[r.get("doc_id") for r in (pack.get("results") or [])],
        n_chunks=len(chunks),
        chunk_summaries=[
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "section": c.section,
                "text_preview": c.text[:180],
            }
            for c in chunks
        ],
        omitted=pack.get("omitted"),
        yaml_chars=len(yaml_text),
        pack_yaml_path=str(cfg.answer_pack_path),
    )
    return GraphRetrievalResult(chunks=chunks, pack=pack, yaml_text=yaml_text)
